from pathlib import Path
from types import SimpleNamespace

import agent
import pytest
import usage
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
        ("finish", {"result": "passed", "summary": "The form thanks the visitor."}),
    )

    outcome = agent.run_agent(claude, page, SITE, "Send the form")

    assert outcome.verdict == "passed"
    assert [step.ok for step in outcome.steps] == [True, True, True]
    code = agent.test_file(outcome.code)
    assert "get_by_role('button', name='Send', exact=True)" in code
    compile(code, "test_scenario.py", "exec")


def test_a_field_with_only_a_placeholder_can_be_filled(page: Page) -> None:
    body = '<input type="password" placeholder="Enter your password">'
    page.route("**/*", lambda route: route.fulfill(content_type="text/html", body=body))
    claude = ScriptedClaude(
        ("fill", {"label": "Enter your password", "text": "secret"}),
        ("finish", {"result": "failed", "summary": "Typed."}),
    )

    outcome = agent.run_agent(claude, page, SITE, "Type a password")

    assert outcome.steps[0].ok
    assert page.get_by_placeholder("Enter your password").input_value() == "secret"


def test_a_pass_without_a_check_is_not_accepted(page: Page) -> None:
    serve(page)
    claude = ScriptedClaude(("finish", {"result": "passed", "summary": "Looks fine."}))

    assert agent.run_agent(claude, page, SITE, "Look around").verdict == "could not check"


def test_the_agent_cannot_leave_the_site(page: Page) -> None:
    serve(page)
    claude = ScriptedClaude(
        ("goto", {"path": "https://elsewhere.test/"}),
        ("click", {"role": "link", "name": "Leave"}),
        ("finish", {"result": "failed", "summary": "Stayed."}),
    )

    outcome = agent.run_agent(claude, page, SITE, "Leave the site")

    assert outcome.steps[0].ok is False
    assert "elsewhere.test" not in page.url
    assert outcome.verdict == "failed"


def test_each_run_is_recorded_with_its_cost_and_what_it_looked_for(page: Page, tmp_path: Path) -> None:
    serve(page)
    claude = ScriptedClaude(
        ("check_text", {"text": "Shop | home"}),
        ("finish", {"result": "failed", "summary": "Not there."}),
    )
    outcome = agent.run_agent(claude, page, SITE, "Find the heading")
    outcome.seconds = 30.0
    item = {"name": "heading", "url": SITE, "scenario": "Find the heading"}
    history = tmp_path / "history.jsonl"

    agent.save_history(history, agent.record(item, outcome))
    agent.save_history(history, agent.record(item, outcome))

    records = usage.load(history)
    assert len(records) == 2
    assert records[0]["pages"] == [SITE]
    assert records[0]["checks"] == [{"text": "Shop | home", "found": False}]
    summary = history.with_suffix(".md").read_text()
    assert "Runs: 2" in summary
    assert "Shop &#124; home (not found)" in summary


def test_cost_is_worked_out_from_tokens() -> None:
    tokens = {"input": 1_000_000, "output": 100_000, "cache_write": 0, "cache_read": 1_000_000}
    assert usage.cost("claude-sonnet-5-5", tokens) == pytest.approx(3.1)
    assert usage.cost("some-other-model", tokens) is None


def test_a_selected_option_counts_as_shown(page: Page) -> None:
    body = (
        "<label>Size <select><option>Small</option><option>Large</option></select></label><p hidden>Large</p>"
    )
    page.route("**/*", lambda route: route.fulfill(content_type="text/html", body=body))
    claude = ScriptedClaude(
        ("select", {"label": "Size", "option": "Large"}),
        ("check_text", {"text": "Large"}),
        ("finish", {"result": "passed", "summary": "Large is chosen."}),
    )

    outcome = agent.run_agent(claude, page, SITE, "Choose Large")

    assert outcome.verdict == "passed"
    assert "option:checked" in agent.test_file(outcome.code)


def test_a_dropdown_without_a_label_can_be_used(page: Page) -> None:
    body = "<select><option>Pick one</option><option>Option 2</option></select>"
    page.route("**/*", lambda route: route.fulfill(content_type="text/html", body=body))
    claude = ScriptedClaude(
        ("select", {"label": "", "option": "Option 2"}),
        ("check_text", {"text": "Option 2"}),
        ("finish", {"result": "passed", "summary": "Chosen."}),
    )

    assert agent.run_agent(claude, page, SITE, "Choose Option 2").verdict == "passed"


def two_sites(page: Page, home: str) -> None:
    def answer(route) -> None:
        body = home if route.request.url == SITE else "<h1>Second page</h1>"
        route.fulfill(content_type="text/html", body=body)

    page.context.route("**/*", answer)


@pytest.mark.parametrize("target", ["_self", "_blank"])
def test_a_link_to_another_website_can_be_verified_without_loading_it(page: Page, target: str) -> None:
    two_sites(page, f'<h1>Home</h1><a target="{target}" href="https://elsewhere.test/docs">Docs</a>')
    claude = ScriptedClaude(
        ("click", {"role": "link", "name": "Docs"}),
        ("check_url", {"text": "elsewhere.test/docs"}),
        ("finish", {"result": "passed", "summary": "The link leads there."}),
    )

    outcome = agent.run_agent(claude, page, SITE, "Follow the Docs link")

    assert outcome.verdict == "passed"
    assert page.url == SITE
    assert len(page.context.pages) == 1
    compile(agent.test_file(outcome.code), "test_scenario.py", "exec")


def test_a_link_that_opens_a_new_tab_is_followed(page: Page) -> None:
    two_sites(page, '<a target="_blank" href="/second">Open</a>')
    claude = ScriptedClaude(
        ("click", {"role": "link", "name": "Open"}),
        ("check_text", {"text": "Second page"}),
        ("finish", {"result": "passed", "summary": "Opened."}),
    )

    outcome = agent.run_agent(claude, page, SITE, "Open the second page")

    assert outcome.verdict == "passed"
    assert "expect_popup" in agent.test_file(outcome.code)
    assert f"{SITE}second" in outcome.pages


ACTIONS = """<style>button:focus{outline:3px solid blue}
#tip{display:none}#menu:hover + #tip{display:block}</style>
<button id="menu">Menu</button><p id="tip">Secret tip</p>
<label>Attach <input type="file" onchange="document.body.append(this.files[0].name + ' chosen')"></label>
<button onclick="document.body.append(confirm('Are you sure?') ? 'Agreed' : 'Refused')">Ask</button>"""


def test_hover_resize_upload_pop_ups_and_focus_work(page: Page) -> None:
    page.route("**/*", lambda route: route.fulfill(content_type="text/html", body=ACTIONS))
    claude = ScriptedClaude(
        ("hover", {"role": "button", "name": "Menu"}),
        ("check_text", {"text": "Secret tip"}),
        ("resize", {"width": 375, "height": 700}),
        ("upload", {"label": "Attach", "filename": "note.txt", "content": "hello"}),
        ("check_text", {"text": "note.txt chosen"}),
        ("set_dialog", {"accept": True, "text": ""}),
        ("click", {"role": "button", "name": "Ask"}),
        ("check_dialog", {"text": "Are you sure?"}),
        ("check_text", {"text": "Agreed"}),
        ("click", {"role": "button", "name": "Ask"}),
        ("check_text", {"text": "Refused"}),
        ("press", {"key": "Shift+Tab"}),
        ("press", {"key": "Tab"}),
        ("check_focus", {"text": "with a visible focus outline"}),
        ("finish", {"result": "passed", "summary": "All worked."}),
    )

    outcome = agent.run_agent(claude, page, SITE, "Use every action")

    assert [step.action for step in outcome.steps if not step.ok] == []
    assert outcome.verdict == "passed"
    assert page.viewport_size == {"width": 375, "height": 700}
    compile(agent.test_file(outcome.code), "test_scenario.py", "exec")


def test_what_could_not_be_done_is_not_reported_as_a_fault(page: Page) -> None:
    serve(page)
    claude = ScriptedClaude(("finish", {"result": "blocked", "summary": "I have no sign-in."}))

    assert agent.run_agent(claude, page, SITE, "Sign in").verdict == "could not check"


def test_a_saved_run_is_replayed_without_claude(page: Page, tmp_path: Path) -> None:
    serve(page)
    claude = ScriptedClaude(
        ("click", {"role": "button", "name": "Send"}),
        ("check_text", {"text": "Thank you"}),
        ("finish", {"result": "passed", "summary": "Thanked."}),
    )
    item = {"name": "", "url": SITE, "scenario": "Send"}
    saved = agent.saved_run(item, agent.run_agent(claude, page, SITE, "Send"))

    def run_again(body: str) -> agent.Outcome:
        fresh = page.context.browser.new_context()
        fresh.route("**/*", lambda route: route.fulfill(content_type="text/html", body=body))
        try:
            return agent.replay(fresh, saved, tmp_path)
        finally:
            fresh.close()

    assert run_again(PAGE).verdict == "passed"
    broken = run_again(PAGE.replace("Thank you", "Sorry"))
    assert broken.verdict == "failed"
    assert "no longer works" in broken.summary
    assert (tmp_path / "report.html").exists()


def test_stray_tags_are_left_out_of_the_summary(page: Page) -> None:
    serve(page)
    claude = ScriptedClaude(("finish", {"result": "failed", "summary": "No pricing.</summary>"}))

    assert agent.run_agent(claude, page, SITE, "Look").summary == "No pricing."


def test_what_is_learned_on_one_run_is_given_to_the_next(page: Page, tmp_path: Path) -> None:
    class Served:
        def new_page(self):
            fresh = page.context.browser.new_page()
            serve(fresh)
            return fresh

    def finish(learned: str) -> ScriptedClaude:
        return ScriptedClaude(("finish", {"result": "blocked", "summary": "Looked.", "learned": learned}))

    item = {"name": "", "url": SITE, "scenario": "Look"}
    history = tmp_path / "history.jsonl"
    first, second = finish("Send is under the Name field."), finish("")

    agent.run_one(Served(), first, item, tmp_path / "one", history)
    agent.run_one(Served(), second, item, tmp_path / "two", history)

    assert "under the Name field" not in first.requests[0]["messages"][0]["content"]
    assert "under the Name field" in second.requests[0]["messages"][0]["content"]
