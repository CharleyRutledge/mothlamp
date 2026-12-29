<img src="docs/images/logo.svg" alt="Mothlamp logo" width="120">

# Mothlamp

Draws your bugs into the light.

[![Tests](https://github.com/CharleyRutledge/mothlamp/actions/workflows/tests.yml/badge.svg)](https://github.com/CharleyRutledge/mothlamp/actions/workflows/tests.yml)

Test any website by saying what to check in plain English, or ask it to test everything. Claude drives a real
browser, verifies the result, and saves the steps as a test you can rerun without Claude.

- **One check:** describe it, and watch it run
- **Everything:** it explores the site, plans the checks, runs them and tests the API calls it saw
- **Honest results:** passed, failed or could not check, with a screenshot of every step

![Mothlamp finds a basket total that ignores the quantity](docs/images/demo.gif)

The steps, result, time and cost are from a real run on [an example shop](https://charleyrutledge.github.io/mothlamp/shop/) that has bugs on purpose.
The pictures were taken again for clarity, and the red box was added.

## See a report

[![Part of a report listing the failed checks](docs/images/report.png)](https://charleyrutledge.github.io/mothlamp/sample-report/)

[Open the full report](https://charleyrutledge.github.io/mothlamp/sample-report/). Told only `everything`, it ran 31 checks for about $0.04 and found
three of the shop's four bugs. The fourth, the wrong basket total, took the one sentence above.

<details>
<summary>The four bugs</summary>

- The basket total ignores the quantity.
- The search finds nothing unless the capital letters match.
- The contact form accepts empty fields and wrong email addresses.
- The delivery time never loads.

</details>

Try it yourself once it is installed:

```bash
mothlamp run https://charleyrutledge.github.io/mothlamp/shop/ "add a Storm Lantern to the basket, change its quantity to 3 and check that the total is right"
```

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

To update, run `mothlamp update`, or run the same line again. You get the newest
[release](https://github.com/CharleyRutledge/mothlamp/releases), and `mothlamp --version` shows yours. Mothlamp
checks GitHub once a day and tells you when there is a new one; set `MOTHLAMP_NO_UPDATE_CHECK` to `1` to stop that.

## Use

```bash
mothlamp
```

Give it a website, say whether you want to watch the browser, then type what to test, or `everything`. It asks for
your API key when it first needs it, and asks again if the key is refused.

```text
> log in as jane with password secret123 and check that the dashboard is shown
> everything, log in as jane with password secret123
```

![A moth beside an oil lamp in the terminal](docs/images/moth.png)

| At the `>` prompt | What it does |
|---|---|
| `everything` | Test the whole site |
| `r` | Run the last test again, or all the checks after `everything`, free and without Claude |
| `/site <address>` | Test another website |
| `/show` | Show or hide the browser |
| `/report` | Open the last report |
| `/history` | Time and cost of your runs |
| `/quit` | Leave |

| Command | What it does |
|---|---|
| `mothlamp run <address> "<scenario>" --show` | Test one scenario |
| `mothlamp all <address>` | Test everything on a site |
| `mothlamp again` | Run the last test or checks again from their saved steps |
| `mothlamp update` | Get the newest version |
| `mothlamp learned <address>` | What it remembers about a site |
| `mothlamp forget <address>` | Erase those notes |
| `mothlamp history` | Time and cost of your runs |
| `mothlamp uninstall` | Remove the program, the command, your reports and the browsers it downloaded |

`uninstall` lists what it will delete and asks first. Add `--keep-browsers` to leave the browsers.

The welcome picture holds still. A small moth moves its wings while the agent works; set `MOTHLAMP_STILL` to
`1` to stop that too.

## Test everything

Type `everything` at the prompt, or run:

```bash
mothlamp all https://your-site.com --note "log in as jane with password secret123"
```

1. It explores up to 40 pages of the site.
2. Claude plans a check for every feature it found, and shows the list with an estimated cost.
3. After you say yes, it runs each check and gives each its own verdict.
4. It records console errors, failed requests and the API calls the site makes.
5. It sends the site's own GET calls again to check they answer, and writes them to `test_api.py`.

| Option | What it does |
|---|---|
| `--plan` | Show the plan and stop |
| `--checks 10` | Run only the 10 most important |
| `--pages 80` | Explore more pages |
| `--yes` | Run without asking |

It does not sign in while exploring, so pages behind a login are planned only from your note. It does not send
POST or DELETE calls again. The report lists what was not covered.

## Verdicts

| Verdict | Meaning |
|---|---|
| passed | It checked the result and the site behaved as described |
| failed | It saw the site behave differently |
| could not check | It could not carry out or observe the check, so this says nothing about the site |

Read a failure before filing it: a check can expect something the site was never meant to do.

## Safety

- **Orders and payments:** it stops buttons and requests that look like ordering or paying.
- **Deleting:** it stops these too, unless you ask for it, as in "delete the note and check that it is gone".
- **Other websites:** it does not act on them. If your site redirects to one, it comes back.
- **Passwords:** write them as `password secret123`. Reports, saved tests and history show `[password]` instead.
  Replaying asks for it, or reads `MOTHLAMP_PASSWORD`, then `MOTHLAMP_PASSWORD_2` for a second one.

It recognises orders and deletions by their names and addresses, so an unusually named one can get through. Use a
test site or a test account when a mistake would matter. Screenshots show whatever the page shows.

## It learns your site

After a test, Mothlamp notes how to get around the site, such as where something is or how a control has to be
used, and gives those notes to later tests and plans. It keeps up to 20 per site on your computer. Text you
typed into the site and email addresses are left out.

```bash
mothlamp learned https://your-site.com
```

```bash
mothlamp forget https://your-site.com
```

The notes come from what Claude read on the pages, so they can be wrong. Forget them if results look odd, or
after the site changes a lot.

## What it can do

Click, type, choose from lists, press keys, hover, resize the window, follow new tabs, upload a small text
file, answer pop-up boxes, check the page title, check that something is not shown and see which element has keyboard focus. Links to other websites are not loaded; it
checks that they lead to the right address.

It cannot drag and drop, test mobile apps or judge how a page looks.

## What you get

Each check writes a `report.html` with a screenshot of every step, a `recording.gif`, and a `test_scenario.py`
that replays the steps. Testing everything adds one summary report, `apis.json` and `test_api.py`. The summary
shows the last screen of every check that did not pass. The results before the last ones are kept in
`everything-previous`.

Claude Haiku does the work. A simple check costs a fraction of a cent, and `mothlamp history` shows the time
and estimated cost of your runs. Page content is sent to Claude, so test only sites you are allowed to test.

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

Each agent run is billed to your key. In a public repository anyone can see what you type into these workflows,
and their logs and reports. The Agent workflow also saves its history on the `pr-reports` branch.

## Releasing

1. Change the number in `VERSION` and merge it.
2. Start the **Release** workflow. It refuses if Tests and Install have not passed for exactly that code.

People get a change only when it is released. Until the first release, they get `main`.

## Contributing

Bug reports and pull requests are welcome. Read [how to contribute](CONTRIBUTING.md) first. Only the owner
approves and merges changes.

## Security

Report a security problem [privately](SECURITY.md), not in a public issue.

## License

[Apache License 2.0](LICENSE). You may use, change and share Mothlamp, including commercially. If you share it
or something built from it, include the license and keep the credit in [NOTICE](NOTICE). If it helps your work,
a mention of Mothlamp is appreciated.

## More

- [Documentation site](https://charleyrutledge.github.io/mothlamp/)
- [System design](docs/system-design.md)
- `.github/agents/`, `.github/prompts/` and `.github/instructions/` hold GitHub Copilot helpers for exploring a
  site and writing tests with the [Playwright MCP server](https://github.com/microsoft/playwright-mcp).
