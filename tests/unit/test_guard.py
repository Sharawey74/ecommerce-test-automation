"""Self-test for ``guard``: 5xx and blank pages skip, real pages pass. Local pages only."""

from __future__ import annotations

import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from selenium.webdriver.remote.webdriver import WebDriver

from vv.utils.guard import (
    guard,
    no_answer_reason,
    skip_if_server_error,
    skip_if_unanswered,
    unavailable_reason,
    watch_requests,
)


@pytest.mark.parametrize(
    ("status", "title", "body", "expected"),
    [
        (200, "Automation Exercise", "Home Products", None),
        (0, "Local page", "hello", None),
        (503, "Service Unavailable", "busy", "HTTP 503"),
        (500, "", "", "HTTP 500"),
        (0, "503 Service Temporarily Unavailable", "nginx", "error page"),
        (0, "", "", "blank page"),
        (200, "   ", "\n", "blank page"),
        (404, "Not found", "missing", None),
    ],
)
def test_unavailable_reason(status: int, title: str, body: str, expected: str | None) -> None:
    reason = unavailable_reason(status, title, body)
    if expected is None:
        assert reason is None
    else:
        assert reason is not None
        assert expected in reason


class _Handler(BaseHTTPRequestHandler):
    """``/<status>`` answers that HTTP status with a small HTML page."""

    def do_GET(self) -> None:
        status = int(self.path.strip("/") or 200)
        body = f"<!doctype html><title>status {status}</title><p>status {status}</p>".encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:  # keep pytest output clean
        pass


@pytest.fixture(scope="module")
def local_server() -> Iterator[str]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    server.server_close()


def test_guard_passes_a_normal_page(driver: WebDriver, local_server: str) -> None:
    driver.get(f"{local_server}/200")
    guard(driver)


def test_guard_skips_on_http_503(driver: WebDriver, local_server: str) -> None:
    driver.get(f"{local_server}/503")
    with pytest.raises(pytest.skip.Exception, match="HTTP 503"):
        guard(driver)


def test_guard_skips_on_blank_page(driver: WebDriver, tmp_path: Path) -> None:
    page = tmp_path / "blank.html"
    page.write_text("<!doctype html><html><body></body></html>", encoding="utf-8")
    driver.get(page.as_uri())
    with pytest.raises(pytest.skip.Exception, match="blank page"):
        guard(driver)


@pytest.mark.parametrize(
    ("statuses", "expected"),
    [([], "no answer"), ([503], "HTTP 503"), ([200, 502], "HTTP 502"), ([200], None), ([0], None)],
)
def test_no_answer_reason(statuses: list[int], expected: str | None) -> None:
    reason = no_answer_reason("/add_to_cart/", statuses)
    if expected is None:
        assert reason is None
    else:
        assert reason is not None
        assert expected in reason


# Read the body, then give the browser a moment to record the Resource Timing entry; in a real
# test the check runs only after a 10 s wait, so the entry is there long before.
_FETCH_JS = (
    "const done = arguments[1];"
    "fetch(arguments[0]).then(r => r.text()).finally(() => setTimeout(done, 300));"
)


def test_skip_if_unanswered_reads_ajax_status(driver: WebDriver, local_server: str) -> None:
    driver.get(f"{local_server}/200")

    watch_requests(driver)
    driver.execute_async_script(_FETCH_JS, f"{local_server}/201")
    skip_if_unanswered(driver, "/201")  # answered: no skip

    watch_requests(driver)
    driver.execute_async_script(_FETCH_JS, f"{local_server}/503")
    with pytest.raises(pytest.skip.Exception, match="HTTP 503 on /503"):
        skip_if_unanswered(driver, "/503")

    watch_requests(driver)  # nothing sent since: counts as unanswered
    with pytest.raises(pytest.skip.Exception, match="no answer to /503"):
        skip_if_unanswered(driver, "/503")


def test_skip_if_server_error_ignores_a_call_never_sent(
    driver: WebDriver, local_server: str
) -> None:
    driver.get(f"{local_server}/200")

    watch_requests(driver)  # nothing sent: the page refused the input, no skip
    skip_if_server_error(driver, "/503")

    watch_requests(driver)
    driver.execute_async_script(_FETCH_JS, f"{local_server}/201")
    skip_if_server_error(driver, "/201")  # answered: no skip

    watch_requests(driver)
    driver.execute_async_script(_FETCH_JS, f"{local_server}/503")
    with pytest.raises(pytest.skip.Exception, match="HTTP 503 on /503"):
        skip_if_server_error(driver, "/503")
