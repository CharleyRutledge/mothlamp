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
| `mothlamp all <address>` | Test everything on a site |
| `mothlamp history` | Time and cost of your runs |
| `mothlamp uninstall` | Remove the program, the command, your reports and the browsers it downloaded |

`uninstall` lists what it will delete and asks first. Add `--keep-browsers` to leave the browsers.

The welcome picture holds still. A small moth moves its wings while the agent works; set `MOTHLAMP_STILL` to
`1` to stop that too.

## Test everything

Type `everything` at the prompt, or run `mothlamp all <address>`. To give it a test login, add it after the word:
`everything, log in as jane with password secret123`.

1. It explores up to 40 pages of the site.
2. Claude plans a check for every feature it found, and shows the list with an estimated cost.
3. After you say yes, it runs each check and gives each its own verdict.
4. It records console errors, failed requests and the API calls the site makes.
5. It sends the site's own GET calls again to check they answer, and writes them to `test_api.py`.

Claude Haiku runs the checks. To spend less, add `--checks 10` to run only the most important.

Each check ends as passed, failed or could not check. Only failed means the site was seen to behave differently.

The report lists what was not covered. It does not place orders, pay or delete, and it does not send POST or
DELETE calls again.

## What you get

Each run writes a `report.html` with a screenshot of every step, a `recording.gif`, and a `test_scenario.py`
that replays the steps. It records the time taken, the pages visited, what was checked and an estimated cost,
worked out from list prices.

The agent cannot open pages outside the site you give it, and a pass is only accepted if it verified something
on the page. Page content is sent to Claude, so test only sites you are allowed to test.

## Development

```bash
git clone https://github.com/CharleyRutledge/mothlamp.git
cd mothlamp
./mothlamp setup
.venv/bin/pytest
```

With [Bazelisk](https://github.com/bazelbuild/bazelisk), `bazelisk test //...` runs everything and reuses
passing results until files change.

Lint, which also rejects comments and emojis:

```bash
ruff check .
ruff format --check .
yamllint --strict .
python scripts/lint.py
```

A pull request from the owner or Dependabot merges by itself once Tests and Install pass; keep it a draft to hold
it back.

On every pull request, GitHub Actions posts a report of what changed, why, what was tested, the unit test results
and the changed files. The description needs **What changed**, **Why** and **What was tested**.

Dependabot proposes version updates weekly. To change packages yourself, edit `requirements.in`, then run:

```bash
pip install pip-tools
pip-compile --generate-hashes --no-header --no-annotate --strip-extras -o requirements.txt requirements.in
```

## On GitHub

| To | Do this |
|---|---|
| Run the agent | Add the secret `ANTHROPIC_API_KEY`, then start the **Agent** workflow |
| Test everything on several sites at once | Start the **Everything** workflow with a list of addresses |
| Check how often the verdicts are right | Start the **Score** workflow |
| Run `scenarios.json` daily | Add the variable `RUN_SCENARIOS` with the value `true` |

Each agent run is billed to your key.

## More

- [System design](docs/system-design.md)
- `.github/agents/`, `.github/prompts/` and `.github/instructions/` hold GitHub Copilot helpers for exploring a
  site and writing tests with the [Playwright MCP server](https://github.com/microsoft/playwright-mcp).
