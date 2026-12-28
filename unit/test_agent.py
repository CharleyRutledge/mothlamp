from types import SimpleNamespace

import agent
from playwright.sync_api import Page

SITE = "https://shop.test/"
PAGE = """<h1>Shop</h1><label>Name <input></label>
<button onclick="document.body.append('Thank you')">Send</button>
<a href="https://elsewhere.test/">Leave</a>"""


class ScriptedClaude:
    def __init__(self, *calls: tuple[str, dict]) -> None:
        self.calls = list(calls)
        self.requests: list[dict] = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **request) -> SimpleNamespace:
        self.requests.append(request)
        name, given = self.calls.pop(0)
        block = SimpleNamespace(type="tool_use", id=f"call-{len(self.requests)}", name=name, input=given)
        return SimpleNamespace(stop_reason="tool_use", content=[block])


def serve(page: Page) -> None:
    page.route("**/*", lambda route: route.fulfill(content_type="text/html", body=PAGE))


def test_a_checked_scenario_passes_and_becomes_a_test(page: Page) -> None:
    serve(page)
    claude = ScriptedClaude(
        ("fill", {"label": "Name", "text": "Ada"}),
        ("click", {"role": "button", "name": "Send"}),
        ("check_text", {"text": "Thank you"}),
        ("finish", {"passed": True, "summary": "The form thanks the visitor."}),
    )

    outcome = agent.run_agent(claude, page, SITE, "Send the form")

    assert outcome.verdict == "passed"
    assert [step.ok for step in outcome.steps] == [True, True, True]
    code = agent.test_file(outcome.code)
    assert "get_by_role('button', name='Send', exact=True)" in code
    compile(code, "test_scenario.py", "exec")


def test_a_pass_without_a_check_is_not_accepted(page: Page) -> None:
    serve(page)
    claude = ScriptedClaude(("finish", {"passed": True, "summary": "Looks fine."}))

    assert agent.run_agent(claude, page, SITE, "Look around").verdict == "unverified"


def test_the_agent_cannot_leave_the_site(page: Page) -> None:
    serve(page)
    claude = ScriptedClaude(
        ("goto", {"path": "https://elsewhere.test/"}),
        ("click", {"role": "link", "name": "Leave"}),
        ("finish", {"passed": False, "summary": "Stayed."}),
    )

    outcome = agent.run_agent(claude, page, SITE, "Leave the site")

    assert outcome.steps[0].ok is False
    assert "elsewhere.test" not in page.url
    assert outcome.verdict == "failed"
