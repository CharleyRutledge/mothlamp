# Automated Manual Testing

[![Tests](https://github.com/CharleyRutledge/Automated-Manual-Testing-Agent/actions/workflows/tests.yml/badge.svg)](https://github.com/CharleyRutledge/Automated-Manual-Testing-Agent/actions/workflows/tests.yml)

Browser tests and AI testing prompts for the [Bellatrix demo shop](https://demos.bellatrix.solutions/),
a public practice site. Built with Python, pytest, and Playwright.

## What is tested

| Area | Checks | File |
|---|---|---|
| Shop | Product list, price sorting, search with and without matches | `tests/test_shop.py` |
| Cart | Totals with VAT, removing an item, checkout summary | `tests/test_cart.py` |
| Forms and navigation | Contact form validation, login form, main menu | `tests/test_forms_and_navigation.py` |

The demo site is shared, so the tests never place an order, send the contact form, or submit a login.

### Known defect found

Clicking **Submit** on an empty contact form shows no error messages; the browser console logs
`Failed to update token`. The test for this is marked `xfail`, so it is reported without failing the run.

## Pull request reports

GitHub Actions lints and runs the tests with Bazel on every pull request and push to `main`, first in
Chromium, then in [Lightpanda](https://github.com/lightpanda-io/browser), a lightweight headless browser.

Each pull request gets a comment that shows the screenshots and links to one HTML page with:

- what changed, why, and what was tested (from the pull request description)
- results from both browsers
- a Chromium screenshot from each browser test, with the tests you changed first
- every changed file and its diff

The workflow stores the screenshots on a separate `pr-reports` branch. Pull requests from forks get the
HTML report only.

The check fails if the description leaves out **What changed**, **Why**, or **What was tested**.

## Run it

Needs Python 3.10 or newer.

```bash
git clone https://github.com/CharleyRutledge/Automated-Manual-Testing-Agent.git
cd Automated-Manual-Testing-Agent
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
pytest
```

Useful options:

```bash
pytest --headed
pytest -n 4
pytest tests/test_cart.py
```

To run on Lightpanda (Linux or macOS):

```bash
LIGHTPANDA=1 pytest --screenshot off --video off --tracing off
```

Lightpanda does not render CSS or images, so screenshots in the report come from Chromium.

## Run with Bazel

Install [Bazelisk](https://github.com/bazelbuild/bazelisk) and the browser (`playwright install chromium`), then:

```bash
bazelisk test //...
LIGHTPANDA=1 bazelisk test //...
```

Bazel caches passing results and reruns a test only when its files or dependencies change. A cached pass
does not show how the live site behaves now; the pull request report labels such results `cached`. To force
every test to run, add `--nocache_test_results`.

A daily run on `main`, and any run started by hand, ignores cached results, so a broken shop shows up
within about a day.

## Lint

```bash
ruff check .
ruff format --check .
yamllint --strict .
python scripts/lint.py
```

The last command rejects comments, docstrings, and emojis, and any script or workflow that is missing from
the [system design](docs/system-design.md).

## Updating versions

Dependabot opens weekly pull requests for Python packages, Bazel modules, and GitHub Actions. To change the
Python packages yourself, edit `requirements.in` and run:

```bash
pip install pip-tools
pip-compile --generate-hashes --no-header --no-annotate --strip-extras -o requirements.txt requirements.in
```

When a test fails, its screenshot, video, and trace are saved in `test-results/`. Open a trace with
`playwright show-trace test-results/<folder>/trace.zip`.

## AI-assisted manual testing

`.github/` holds custom agents, prompts, and guidelines for GitHub Copilot in VS Code, used with the
[Playwright MCP server](https://github.com/microsoft/playwright-mcp):

| Folder | Contents |
|---|---|
| `.github/agents/` | Explore a site; generate tests from what was found |
| `.github/prompts/` | Write a test plan, test manually and report, automate a form |
| `.github/instructions/` | The conventions generated tests should follow |
