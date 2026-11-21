"""Create and delete throw-away test accounts through the site's public API.

API 11 ``POST /api/createAccount`` and API 12 ``DELETE /api/deleteAccount`` (form fields).
The site answers HTTP 200 and puts the real result in the JSON ``responseCode``.
Every account uses a unique ``vv-<uuid>@example.com`` address, a generated password and
invented address data; no real personal data is ever sent.
"""

from __future__ import annotations

import secrets
import uuid
from dataclasses import dataclass

import requests

from vv import config
from vv.utils.log import get_logger

log = get_logger(__name__)


class AccountApiError(RuntimeError):
    """The API refused the request."""


class SiteUnavailableError(AccountApiError):
    """The API answered with HTTP 5xx; the caller should skip, not fail."""


@dataclass(frozen=True, slots=True)
class TestUser:
    """An invented user. ``country`` must be one of the site's signup options."""

    __test__ = False  # not a pytest test class

    name: str
    email: str
    password: str
    first_name: str = "Vee"
    last_name: str = "Tester"
    company: str = "VV Course"
    address1: str = "1 Test Street"
    address2: str = "Unit 0"
    country: str = "Canada"
    state: str = "Ontario"
    city: str = "Testville"
    zipcode: str = "A1A 1A1"
    mobile_number: str = "5550100"


def new_test_user() -> TestUser:
    """A user with a unique example.com email and a random password."""
    tag = uuid.uuid4().hex[:12]
    return TestUser(
        name=f"VV {tag[:6]}",
        email=f"vv-{tag}@example.com",
        password=secrets.token_urlsafe(12),
    )


def _call(method: str, path: str, data: dict[str, str], expected_code: int) -> None:
    resp = requests.request(
        method, f"{config.BASE_URL}{path}", data=data, timeout=config.API_TIMEOUT_S
    )
    if resp.status_code >= 500:
        raise SiteUnavailableError(f"{method} {path}: HTTP {resp.status_code}")
    resp.raise_for_status()
    body = resp.json()
    if body.get("responseCode") != expected_code:
        raise AccountApiError(f"{method} {path}: {body}")


def create_account(user: TestUser) -> None:
    """Register ``user``; raises when the site does not answer 201 'User created!'."""
    _call(
        "POST",
        "/api/createAccount",
        {
            "name": user.name,
            "email": user.email,
            "password": user.password,
            "title": "Mr",
            "birth_date": "1",
            "birth_month": "1",
            "birth_year": "2000",
            "firstname": user.first_name,
            "lastname": user.last_name,
            "company": user.company,
            "address1": user.address1,
            "address2": user.address2,
            "country": user.country,
            "zipcode": user.zipcode,
            "state": user.state,
            "city": user.city,
            "mobile_number": user.mobile_number,
        },
        expected_code=201,
    )
    log.info("created test account %s", user.email)


def delete_account(user: TestUser) -> None:
    """Delete ``user``; raises when the site does not answer 200 'Account deleted!'."""
    _call(
        "DELETE",
        "/api/deleteAccount",
        {"email": user.email, "password": user.password},
        expected_code=200,
    )
    log.info("deleted test account %s", user.email)
