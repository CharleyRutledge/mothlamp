<img src="docs/images/logo.svg" alt="Mothlamp logo" width="120">

# Mothlamp

Draws your bugs into the light.

[![Tests](https://github.com/CharleyRutledge/mothlamp/actions/workflows/tests.yml/badge.svg)](https://github.com/CharleyRutledge/mothlamp/actions/workflows/tests.yml)

Manual testing is slow and hard to show. This project has an agent that tests a website from a plain-English
scenario, and a test suite that shows on every pull request what was checked and how the pages looked.

- **Agent:** Claude drives a browser, verifies the result, and saves its steps as a normal test
- **Coverage:** three browser engines and eight screen sizes, with visual, accessibility, speed, and flakiness checks
- **Evidence:** one HTML report per pull request, with screenshots

It tests the [Bellatrix demo shop](https://demos.bellatrix.solutions/), a public practice site, and is built with
Python, pytest, Playwright, and Bazel.

![The test report](docs/images/report.png)

## Try it

You need git, Python 3.11 or newer and an Anthropic API key.

macOS, Linux or WSL:

```bash
curl -fsSL https://raw.githubusercontent.com/CharleyRutledge/mothlamp/main/install.sh | bash
```

Windows PowerShell:

```powershell
irm https://raw.githubusercontent.com/CharleyRutledge/mothlamp/main/install.ps1 | iex
```

Then run it from any folder:

```bash
mothlamp
```

Running the install line again updates it, and `mothlamp uninstall` removes it. From a clone of this repository, use `./mothlamp setup` and then
`./mothlamp`.

Mothlamp greets you with a moth beside an oil lamp, asks what to test, shows the browser working, and
prints each step. Type a test at the `>` prompt, or `/help` for the commands.

![A moth flying around an oil lamp in the terminal](docs/images/moth.png)

The picture holds still. While the agent works, a small one-line moth slowly moves its wings. To stop that too,
set `MOTHLAMP_STILL` to `1` before you start.

| Command | What it does |
|---|---|
| `mothlamp` | Asks for a website and a scenario |
| `mothlamp run URL "scenario" --show` | Tests one scenario and shows the browser |
| `mothlamp scenarios` | Runs every scenario in `scenarios.json` |
| `mothlamp history` | Time and cost of the runs on this computer |
| `mothlamp tests -n 4` | Runs the browser tests |
| `mothlamp uninstall` | Lists what it will delete, asks, then removes the installed copy |

## The agent

Give it a website and a scenario in plain English. Claude drives the browser, checks what the scenario
expects, and writes `report/agent/report.html` with a screenshot of every step, a `recording.gif` of the run,
and a `test_scenario.py` that replays the steps without Claude.

![The agent adding a product to the cart and checking the total](docs/images/agent.gif)

```bash
ant auth login
python scripts/agent.py https://demos.bellatrix.solutions/ "Add Falcon 9 to the cart and check the total includes VAT"
```

Instead of signing in, you can set `ANTHROPIC_API_KEY`. The `ant` command comes from the
[Claude CLI](https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart).

To run it on GitHub, add a repository secret named `ANTHROPIC_API_KEY`, then start the **Agent** workflow
from the Actions tab. Each run is billed to that key.

Leave both inputs empty, or run `python scripts/agent.py`, to run every scenario in `scenarios.json`. To run
them daily on GitHub, add a repository variable named `RUN_SCENARIOS` with the value `true`.

The agent cannot open pages outside the site you give it, and a pass is only accepted if it verified
something on the page. Give it only sites you are allowed to test.

### Time and cost

Every run records how long it took, the pages it looked at, what it looked for, and an estimated cost from the
tokens used. Each run's report shows its own figures, and `history.html` shows all runs with totals by month.
Runs on GitHub are kept in [agent/history.md on the `pr-reports` branch](../../blob/pr-reports/agent/history.md).
The cost is worked out from list prices; the Claude Console shows what you are billed.

## What is tested

| Area | Checks | File |
|---|---|---|
| Shop | Product list, price sorting, search with and without matches | `tests/test_shop.py` |
| Cart | Totals with VAT, removing an item, checkout summary | `tests/test_cart.py` |
| Forms and navigation | Contact form validation, login form, main menu | `tests/test_forms_and_navigation.py` |

The demo site is shared, so the tests never place an order, send the contact form, or submit a login.

### Known defects found

- Clicking **Submit** on an empty contact form shows no error messages; the browser console logs
  `Failed to update token`.
- Searching for "Falcon" lists two products, but the count below them says "Showing all 4 results". The agent
  noticed this while running a search scenario.

The tests for these are marked `xfail`, so they are reported without failing the run.

## Screen sizes

Every browser test runs in Chromium, Firefox, and WebKit (the engine of Safari) at eight sizes, listed in
`screens.bzl`: small phone, phone, phone landscape, tablet, tablet landscape, laptop, desktop, and large desktop.
To run one size in one browser:

```bash
pytest --screen phone=390x844 --browser webkit
```

## Pull request reports

GitHub Actions lints and runs the tests with Bazel on every pull request and push to `main`, first in
Chromium, Firefox, and WebKit, then in [Lightpanda](https://github.com/lightpanda-io/browser), a lightweight headless browser.

Each pull request gets a comment that shows the screenshots and links to one HTML page with:

- what changed, why, and what was tested (from the pull request description)
- results from every browser, for each screen size
- slow pages: over twice the usual load time, and at least two seconds more; these fail the run
- visual comparison: before, after, and highlighted differences from the last run on `main`
- accessibility problems found by [axe-core](https://github.com/dequelabs/axe-core)
- flaky tests: ones that both passed and failed in the last 30 runs on `main`
- a Chromium screenshot from every test at every size
- every changed file and its diff

The screenshots come from the live shop, so a visual difference can mean the shop changed, not this code.
Accessibility problems are reported without failing the run, because the shop is not ours to fix.

The workflow stores the comment's images on a separate `pr-reports` branch. Pull requests from forks get the
HTML report only.

The check fails if the description leaves out **What changed**, **Why**, or **What was tested**.

If the daily run fails, the workflow opens an issue, or comments on the one already open.

## Public report

The latest run on `main` can be published as a web page without any source code. It is off by default, and
the page is visible to anyone. To turn it on:

1. In **Settings > Pages**, set the source to **GitHub Actions**. A private repository needs a paid plan.
2. In **Settings > Secrets and variables > Actions > Variables**, add `PUBLISH_REPORT` with the value `true`.

## Run it

Needs Python 3.11 or newer.

```bash
git clone https://github.com/CharleyRutledge/mothlamp.git
cd mothlamp
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium firefox webkit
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
LIGHTPANDA=1 pytest --screenshot off --tracing off
```

Lightpanda does not render CSS or images, so screenshots in the report come from Chromium.

## Run with Bazel

Install [Bazelisk](https://github.com/bazelbuild/bazelisk) and the browsers (`playwright install chromium firefox webkit`), then:

```bash
bazelisk test //...
LIGHTPANDA=1 bazelisk test //... --test_tag_filters=lightpanda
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

When a test fails, its screenshot and trace are saved in `test-results/`. Open a trace with
`playwright show-trace test-results/<folder>/trace.zip`.

## AI-assisted manual testing

`.github/` holds custom agents, prompts, and guidelines for GitHub Copilot in VS Code, used with the
[Playwright MCP server](https://github.com/microsoft/playwright-mcp):

| Folder | Contents |
|---|---|
| `.github/agents/` | Explore a site; generate tests from what was found |
| `.github/prompts/` | Write a test plan, test manually and report, automate a form |
| `.github/instructions/` | The conventions generated tests should follow |
