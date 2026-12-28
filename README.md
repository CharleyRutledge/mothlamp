<img src="docs/images/logo.svg" alt="Mothlamp logo" width="120">

# Mothlamp

Draws your bugs into the light.

[![Tests](https://github.com/CharleyRutledge/mothlamp/actions/workflows/tests.yml/badge.svg)](https://github.com/CharleyRutledge/mothlamp/actions/workflows/tests.yml)

Test any website by saying what to check in plain English. Claude drives a real browser, verifies the result,
and saves the steps as a test you can rerun without Claude.

![The agent carrying out a scenario on a shop](docs/images/agent.gif)

## Install

You need git, Python 3.11 or newer and an [Anthropic API key](https://platform.claude.com/).

macOS, Linux or WSL:

```bash
curl -fsSL https://raw.githubusercontent.com/CharleyRutledge/mothlamp/main/install.sh | bash
```

Windows PowerShell:

```powershell
irm https://raw.githubusercontent.com/CharleyRutledge/mothlamp/main/install.ps1 | iex
```

Run the same line again to update.

## Use

```bash
mothlamp
```

Give it a website, then type what to test:

```text
> log in as jane with password secret123 and check that the dashboard is shown
```

![A moth beside an oil lamp in the terminal](docs/images/moth.png)

| At the `>` prompt | What it does |
|---|---|
| `/site <address>` | Test another website |
| `/show` | Show or hide the browser |
| `/report` | Open the last report |
| `/history` | Time and cost of your runs |
| `/quit` | Leave |

| Command | What it does |
|---|---|
| `mothlamp run <address> "<scenario>" --show` | Test one scenario |
| `mothlamp history` | Time and cost of your runs |
| `mothlamp uninstall` | Remove the program, the command, your reports and the browsers it downloaded |

`uninstall` lists what it will delete and asks first. Add `--keep-browsers` to leave the browsers.

The welcome picture holds still. A small moth moves its wings while the agent works; set `MOTHLAMP_STILL` to
`1` to stop that too.

## What you get

Each run writes a `report.html` with a screenshot of every step, a `recording.gif`, and a `test_scenario.py`
that replays the steps. It records the time taken, the pages visited, what was checked and an estimated cost,
worked out from list prices.

The agent cannot open pages outside the site you give it, and a pass is only accepted if it verified something
on the page. Page content is sent to Claude, so test only sites you are allowed to test.

## Example test suite

The repository also holds a hand-written test suite for one public practice shop, the
[Bellatrix demo shop](https://demos.bellatrix.solutions/), to show how results are reported on a project.

![The test report](docs/images/report.png)

| Area | Checks | File |
|---|---|---|
| Shop | Product list, price sorting, search | `tests/test_shop.py` |
| Cart | Totals with VAT, removing an item, checkout summary | `tests/test_cart.py` |
| Forms and navigation | Contact form, login form, main menu | `tests/test_forms_and_navigation.py` |

It runs in Chromium, Firefox and WebKit at eight screen sizes, listed in `screens.bzl`. It never places an
order, sends a form or submits a login.

It found two faults in the shop, marked `xfail` so they are reported without failing the run:

- Submitting an empty contact form shows no error messages.
- A search lists two products while the count below says four. The agent noticed this one.

On every pull request, GitHub Actions posts a report with screenshots at every size, visual differences,
accessibility problems, slow pages, flaky tests and the changed files.

### Lightpanda

The suite runs a second time in [Lightpanda](https://github.com/lightpanda-io/browser), a lightweight headless
browser, at laptop size on Linux. It is a quick check in a different engine. Lightpanda draws no styles or
images, so it takes no screenshots, and the agent and the `mothlamp` command do not use it.

## Development

```bash
git clone https://github.com/CharleyRutledge/mothlamp.git
cd mothlamp
./mothlamp setup
./mothlamp tests -n 4
```

`setup` installs Chromium. For the other two engines, run `.venv/bin/playwright install firefox webkit`, then
use `./mothlamp tests --browser webkit`. To run on Lightpanda:

```bash
LIGHTPANDA=1 ./mothlamp tests --screenshot off --tracing off
```

With [Bazelisk](https://github.com/bazelbuild/bazelisk), `bazelisk test //...` runs everything and reuses
passing results until files change. A daily run on GitHub ignores the cache.

Lint, which also rejects comments and emojis:

```bash
ruff check .
ruff format --check .
yamllint --strict .
python scripts/lint.py
```

Dependabot proposes version updates weekly. To change packages yourself, edit `requirements.in`, then run:

```bash
pip install pip-tools
pip-compile --generate-hashes --no-header --no-annotate --strip-extras -o requirements.txt requirements.in
```

## On GitHub

| To | Do this |
|---|---|
| Run the agent | Add the secret `ANTHROPIC_API_KEY`, then start the **Agent** workflow |
| Run `scenarios.json` daily | Add the variable `RUN_SCENARIOS` with the value `true` |
| Publish the test report as a web page | Set Pages to **GitHub Actions** and add the variable `PUBLISH_REPORT` as `true` |

Each agent run is billed to your key. A published report is visible to anyone.

## More

- [System design](docs/system-design.md)
- `.github/agents/`, `.github/prompts/` and `.github/instructions/` hold GitHub Copilot helpers for exploring a
  site and writing tests with the [Playwright MCP server](https://github.com/microsoft/playwright-mcp).
