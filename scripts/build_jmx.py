"""Generate the four JMeter plans in jmeter/ from one definition, so they stay consistent.

Usage: python scripts/build_jmx.py        (rewrites jmeter/smoke.jmx, pageload.jmx,
                                            login-load.jmx, stress.jmx)

Open a generated plan in the JMeter GUI to inspect it or take screenshots; run load only from
the terminal (jmeter -n). Limits from docs/rules.md: 1-3 s think time on every flow, at most
200 threads, the whole plan capped at 100 requests/second, no listeners in saved plans.
Thread counts, ramp-up and duration are JMeter properties (-Jusers=... -Jramp=... -Jduration=...),
so a plan can be smoke-tested with 1 thread without editing it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from xml.sax.saxutils import escape

JMETER_DIR = Path(__file__).resolve().parents[1] / "jmeter"

HOST = "quickpizza.grafana.com"
THINK_MIN_MS, THINK_RANGE_MS = 1000, 2000  # uniform 1-3 s
CAP_PER_MIN = 6000  # 100 requests/second for the whole plan
MAX_DURATION_MS = 2000
PIZZA_BODY = (
    '{"maxCaloriesPerSlice":1000,"mustBeVegetarian":false,"excludedIngredients":[],'
    '"excludedTools":[],"maxNumberOfToppings":5,"minNumberOfToppings":2,"customName":""}'
)
ANON_TOKEN = "${__RandomString(16,abcdefghijklmnopqrstuvwxyz0123456789,)}"
STRESS_STEPS = (10, 25, 50, 100, 200)
STRESS_STEP_S = 120

ABORT_SCRIPT = """// Abort rule: stop the test when > 10 % of samples failed over the last 30 s.
def now = System.currentTimeMillis()
def win = props.get('vv.window')
if (win == null) {
    synchronized (props) {
        win = props.get('vv.window')
        if (win == null) {
            win = new java.util.concurrent.ConcurrentLinkedDeque()
            props.put('vv.window', win)
            props.put('vv.window.start', now)
        }
    }
}
win.add([now, prev.isSuccessful()] as Object[])
while (!win.isEmpty() && win.peekFirst()[0] < now - 30000) { win.pollFirst() }
if (now - (props.get('vv.window.start') as long) >= 30000) {
    def all = win.toArray()
    int n = all.length
    int bad = all.count { !it[1] }
    if (n >= 20 && bad > 0.10 * n && props.putIfAbsent('vv.aborted', 'yes') == null) {
        log.error("ABORT: ${bad} of ${n} samples failed in the last 30 s (> 10 %)")
        ctx.getEngine().stopTest()
    }
}
"""


# --- tiny tree model -------------------------------------------------------------------------


@dataclass
class Node:
    xml: str
    children: list[Node] = field(default_factory=list)

    def render(self, indent: int) -> str:
        pad = "  " * indent
        body = "".join(c.render(indent + 1) for c in self.children)
        tree = f"{pad}<hashTree>\n{body}{pad}</hashTree>\n" if body else f"{pad}<hashTree/>\n"
        lines = "".join(f"{pad}{line}\n" for line in self.xml.strip().splitlines())
        return lines + tree


def s(name: str, value: str | int) -> str:
    return f'<stringProp name="{name}">{escape(str(value))}</stringProp>'


def b(name: str, value: bool) -> str:
    return f'<boolProp name="{name}">{"true" if value else "false"}</boolProp>'


def el(tag: str, gui: str, name: str, *props: str, children: list[Node] | None = None) -> Node:
    inner = "\n  ".join(props)
    title = escape(name, {'"': "&quot;"})
    xml = f'<{tag} guiclass="{gui}" testclass="{tag}" testname="{title}">\n  {inner}\n</{tag}>'
    return Node(xml, children or [])


def no_args() -> str:
    return (
        '<elementProp name="HTTPsampler.Arguments" elementType="Arguments" '
        'guiclass="HTTPArgumentsPanel" testclass="Arguments" testname="User Defined Variables">'
        '<collectionProp name="Arguments.arguments"/></elementProp>'
    )


def raw_body(body: str) -> str:
    return (
        '<elementProp name="HTTPsampler.Arguments" elementType="Arguments">'
        '<collectionProp name="Arguments.arguments">'
        '<elementProp name="" elementType="HTTPArgument">'
        '<boolProp name="HTTPArgument.always_encode">false</boolProp>'
        f'<stringProp name="Argument.value">{escape(body)}</stringProp>'
        '<stringProp name="Argument.metadata">=</stringProp>'
        "</elementProp></collectionProp></elementProp>"
    )


# --- JMeter elements -------------------------------------------------------------------------


def headers(name: str, pairs: dict[str, str]) -> Node:
    items = "".join(
        '<elementProp name="" elementType="Header">'
        f"{s('Header.name', k)}{s('Header.value', v)}</elementProp>"
        for k, v in pairs.items()
    )
    return el(
        "HeaderManager",
        "HeaderPanel",
        name,
        f'<collectionProp name="HeaderManager.headers">{items}</collectionProp>',
    )


def assert_code(code_regex: str) -> Node:
    return el(
        "ResponseAssertion",
        "AssertionGui",
        f"Status {code_regex}",
        f'<collectionProp name="Asserion.test_strings">{s("0", code_regex)}</collectionProp>',
        s("Assertion.custom_message", ""),
        s("Assertion.test_field", "Assertion.response_code"),
        b("Assertion.assume_success", False),
        '<intProp name="Assertion.test_type">1</intProp>',  # matches (regex)
    )


def assert_text(text: str) -> Node:
    return el(
        "ResponseAssertion",
        "AssertionGui",
        f"Body contains {text}",
        f'<collectionProp name="Asserion.test_strings">{s("0", text)}</collectionProp>',
        s("Assertion.custom_message", ""),
        s("Assertion.test_field", "Assertion.response_data"),
        b("Assertion.assume_success", False),
        '<intProp name="Assertion.test_type">16</intProp>',  # substring
    )


def json_extract(var: str, path: str) -> Node:
    return el(
        "JSONPostProcessor",
        "JSONPostProcessorGui",
        f"Extract {var} ({path})",
        s("JSONPostProcessor.referenceNames", var),
        s("JSONPostProcessor.jsonPathExprs", path),
        s("JSONPostProcessor.match_numbers", "1"),
        s("JSONPostProcessor.defaultValues", f"{var.upper()}_NOT_FOUND"),
    )


def regex_header_extract(var: str, regex: str) -> Node:
    return el(
        "RegexExtractor",
        "RegexExtractorGui",
        f"Extract {var} (Set-Cookie)",
        s("RegexExtractor.useHeaders", "true"),
        s("RegexExtractor.refname", var),
        s("RegexExtractor.regex", regex),
        s("RegexExtractor.template", "$1$"),
        s("RegexExtractor.default", f"{var.upper()}_NOT_FOUND"),
        s("RegexExtractor.match_number", "1"),
    )


def http(
    method: str,
    path: str,
    *,
    code: str = "200",
    text: str | None = None,
    body: str | None = None,
    embedded: bool = False,
    extra: list[Node] | None = None,
) -> Node:
    label = f"{method} {path.split('?')[0]}"
    props = [
        s("HTTPSampler.path", path),
        s("HTTPSampler.method", method),
        b("HTTPSampler.follow_redirects", True),
        b("HTTPSampler.use_keepalive", True),
        b("HTTPSampler.postBodyRaw", body is not None),
        raw_body(body) if body is not None else no_args(),
    ]
    if embedded:
        props += [
            b("HTTPSampler.image_parser", True),
            b("HTTPSampler.concurrentDwn", True),
            s("HTTPSampler.concurrentPool", "6"),
            s("HTTPSampler.embedded_url_re", r".*quickpizza\.grafana\.com.*"),
        ]
    children = [assert_code(code)]
    if text:
        children.append(assert_text(text))
    children += extra or []
    return el("HTTPSamplerProxy", "HttpTestSampleGui", label, *props, children=children)


def thread_group(
    name: str, users: str, ramp: str, duration: str | None, delay: int, samplers: list[Node]
) -> Node:
    loops = "-1" if duration else "1"
    props = [
        s("ThreadGroup.on_sample_error", "continue"),
        '<elementProp name="ThreadGroup.main_controller" elementType="LoopController" '
        'guiclass="LoopControlPanel" testclass="LoopController" testname="Loop Controller">'
        f"{s('LoopController.loops', loops)}{b('LoopController.continue_forever', False)}"
        "</elementProp>",
        s("ThreadGroup.num_threads", users),
        s("ThreadGroup.ramp_time", ramp),
        b("ThreadGroup.scheduler", duration is not None),
        s("ThreadGroup.duration", duration or ""),
        s("ThreadGroup.delay", delay if duration else ""),
        b("ThreadGroup.same_user_on_next_iteration", True),
    ]
    think = el(
        "UniformRandomTimer",
        "UniformRandomTimerGui",
        "Think time 1-3 s",
        s("ConstantTimer.delay", THINK_MIN_MS),
        s("RandomTimer.range", THINK_RANGE_MS),
    )
    max_time = el(
        "DurationAssertion",
        "DurationAssertionGui",
        f"Each response under {MAX_DURATION_MS} ms",
        s("DurationAssertion.duration", MAX_DURATION_MS),
    )
    return el("ThreadGroup", "ThreadGroupGui", name, *props, children=[think, max_time, *samplers])


def test_plan(name: str, comment: str, groups: list[Node], extra: list[Node]) -> str:
    defaults = el(
        "ConfigTestElement",
        "HttpDefaultsGui",
        "HTTP Request Defaults",
        no_args(),
        s("HTTPSampler.domain", f"${{__P(host,{HOST})}}"),
        s("HTTPSampler.protocol", "https"),
        s("HTTPSampler.connect_timeout", "10000"),
        s("HTTPSampler.response_timeout", "30000"),
        s("HTTPSampler.implementation", "HttpClient4"),
    )
    cookies = el(
        "CookieManager",
        "CookiePanel",
        "HTTP Cookie Manager",
        '<collectionProp name="CookieManager.cookies"/>',
        b("CookieManager.clearEachIteration", True),
        b("CookieManager.controlledByThreadGroup", False),
    )
    json_header = headers("Content-Type JSON", {"Content-Type": "application/json"})
    cap = Node(
        '<ConstantThroughputTimer guiclass="TestBeanGUI" testclass="ConstantThroughputTimer" '
        'testname="Cap: 100 requests/second, whole plan">\n'
        '  <intProp name="calcMode">1</intProp>\n'  # all active threads
        f"  <doubleProp><name>throughput</name><value>{CAP_PER_MIN}.0</value>"
        "<savedValue>0.0</savedValue></doubleProp>\n"
        "</ConstantThroughputTimer>"
    )
    plan = el(
        "TestPlan",
        "TestPlanGui",
        name,
        s("TestPlan.comments", comment),
        '<elementProp name="TestPlan.user_defined_variables" elementType="Arguments" '
        'guiclass="ArgumentsPanel" testclass="Arguments" testname="User Defined Variables">'
        '<collectionProp name="Arguments.arguments"/></elementProp>',
        b("TestPlan.functional_mode", False),
        b("TestPlan.serialize_threadgroups", False),
        children=[defaults, cookies, json_header, cap, *extra, *groups],
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<jmeterTestPlan version="1.2" properties="5.0" jmeter="5.6.3">\n'
        "  <hashTree>\n" + plan.render(2) + "  </hashTree>\n</jmeterTestPlan>\n"
    )


# --- flows -----------------------------------------------------------------------------------


def browse_flow() -> list[Node]:
    """Anonymous visitor: home page with its resources, then the calls the home page makes."""
    anon = [headers("Anonymous token", {"Authorization": f"Token {ANON_TOKEN}"})]
    return [
        http("GET", "/", text="<title>QuickPizza", embedded=True),
        http("GET", "/api/config", text="faro_app_name"),
        http("GET", "/api/quotes", text='"quotes"'),
        http("GET", "/api/tools", text='"tools"', extra=anon),
        http("POST", "/api/pizza", text='"pizza"', body=PIZZA_BODY, extra=anon),
    ]


def login_flow() -> list[Node]:
    """Seeded user: log in, get a recommendation, rate it, list ratings."""
    auth = [headers("User token", {"Authorization": "Token ${token}"})]
    csv = el(
        "CSVDataSet",
        "TestBeanGUI",
        "Test users (data/users.csv)",
        s("filename", "data/users.csv"),
        s("fileEncoding", "UTF-8"),
        s("variableNames", "username,password"),
        b("ignoreFirstLine", True),
        s("delimiter", ","),
        b("quotedData", False),
        b("recycle", True),
        b("stopThread", False),
        s("shareMode", "shareMode.all"),
    )
    login_body = '{"username":"${username}","password":"${password}","csrf":"${csrf}"}'
    return [
        csv,
        http(
            "POST",
            "/api/csrf-token",
            extra=[regex_header_extract("csrf", r"csrf_token=([^;]+)")],
        ),
        http(
            "POST",
            "/api/users/token/login?set_cookie=true",
            text='"token"',
            body=login_body,
            extra=[json_extract("token", "$.token")],
        ),
        http(
            "POST",
            "/api/pizza",
            text='"pizza"',
            body=PIZZA_BODY,
            extra=[*auth, json_extract("pizza_id", "$.pizza.id")],
        ),
        http(
            "POST",
            "/api/ratings",
            code="20[01]",
            body='{"pizza_id":${pizza_id},"stars":5}',
            extra=auth,
        ),
        http("GET", "/api/ratings", text='"ratings"', extra=auth),
    ]


def abort_rule() -> Node:
    return Node(
        '<JSR223PostProcessor guiclass="TestBeanGUI" testclass="JSR223PostProcessor" '
        'testname="Abort rule: stop at more than 10 % errors over 30 s">\n'
        '  <stringProp name="scriptLanguage">groovy</stringProp>\n'
        '  <stringProp name="parameters"></stringProp>\n'
        '  <stringProp name="filename"></stringProp>\n'
        '  <stringProp name="cacheKey">true</stringProp>\n'
        f'  <stringProp name="script">{escape(ABORT_SCRIPT)}</stringProp>\n'
        "</JSR223PostProcessor>"
    )


def plans() -> dict[str, str]:
    return {
        "smoke.jmx": test_plan(
            "Smoke: every request once",
            "1 user, 1 loop. Checks the script works and gives a baseline.",
            [thread_group("Smoke user", "1", "1", None, 0, browse_flow() + login_flow())],
            [],
        ),
        "pageload.jmx": test_plan(
            "Page load test",
            "10 users, ramp 30 s, hold 2 min (duration 150 s). Anonymous browsing flow.",
            [
                thread_group(
                    "Visitors",
                    "${__P(users,10)}",
                    "${__P(ramp,30)}",
                    "${__P(duration,150)}",
                    0,
                    browse_flow(),
                )
            ],
            [],
        ),
        "login-load.jmx": test_plan(
            "Login load test",
            "20 users, ramp 60 s, hold 3 min (duration 240 s). Seeded user from data/users.csv.",
            [
                thread_group(
                    "Logged-in users",
                    "${__P(users,20)}",
                    "${__P(ramp,60)}",
                    "${__P(duration,240)}",
                    0,
                    login_flow(),
                )
            ],
            [],
        ),
        "stress.jmx": test_plan(
            "Stress test",
            "Steps of 10, 25, 50, 100, 200 users, 2 min each, one after another. "
            "Ceiling 200 users and 100 requests/second. Aborts at > 10 % errors over 30 s.",
            [
                thread_group(
                    f"Step {i + 1}: {users} users",
                    str(users),
                    "10",
                    str(STRESS_STEP_S),
                    i * STRESS_STEP_S,
                    browse_flow(),
                )
                for i, users in enumerate(STRESS_STEPS)
            ],
            [abort_rule()],
        ),
    }


def main() -> None:
    for name, xml in plans().items():
        (JMETER_DIR / name).write_text(xml, encoding="utf-8", newline="\n")
        print(f"wrote jmeter/{name}")


if __name__ == "__main__":
    main()
