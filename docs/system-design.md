# Mothlamp system design

## Summary

Browser tests run against the public Bellatrix demo shop, in Chromium, Firefox, and WebKit at eight
screen sizes, and in Lightpanda. Bazel runs them, and each pull request gets one HTML report of what changed and what was
tested. A separate agent tests any site from a plain-English scenario.

## Components

```mermaid
flowchart LR
    PR[Pull request] --> CI[GitHub Actions: tests.yml]
    CI --> Lint[Lint: ruff, yamllint, lint.py]
    CI --> Bazel[Bazel test targets]
    Bazel --> Chromium
    Bazel --> Firefox
    Bazel --> WebKit
    Firefox --> Site
    WebKit --> Site
    Bazel --> Lightpanda
    Chromium --> Site[Demo shop]
    Lightpanda --> Site
    Bazel --> Results[results.json per target]
    Results --> Report[pr_report.py]
    State[Cached history and screenshots] <--> Report
    Report --> HTML[HTML report]
    Report --> Public[Public page, optional]
    Report --> Shots[pr-reports branch: screenshots]
    HTML --> Comment[PR comment]
    Shots --> Comment
```

| Component | Purpose |
|---|---|
| `tests.yml` | Lints, tests every browser, builds the report, comments, and optionally publishes |
| `agent.yml` | Runs the agent on demand, or the scenario list daily |
| `scenarios.json` | The scenarios the agent runs when none is given |
| `usage.py` | Estimates the cost of each agent run and builds the history of all runs |
| `agent_history.sh` | Loads and saves that history, and the latest recordings, on the `pr-reports` branch |
| `alert.sh` | Opens or updates an issue when a daily run fails |
| `cli.py` | The `mothlamp` command: setup, live agent runs, history, tests, and uninstall |
| `mascot.py` | The still moth and lamp, and the small moth shown while the agent works |
| `install.sh`, `install.ps1` | One-line install on macOS, Linux and Windows |
| `install.yml` | Runs both installers and uninstall on the three systems for every change |
| `uninstall.py` | Removes an installed copy, and refuses to delete a cloned one |
| `installer.py` | The progress bar shown while setup installs packages and the browser |
| `agent.py` | Lets Claude drive the browser, then writes a report and a replayable test |
| `BUILD.bazel` | One test target for each test file, screen size, and browser |
| `screens.bzl` | The screen sizes |
| `bazel_runner.py` | Starts pytest inside Bazel and chooses where results are written |
| `conftest.py` | Sets the screen size, switches to Lightpanda, and records results, screenshots, and accessibility |
| `tests/conftest.py` | Shared cart setup |
| `test_shop.py` | Product list, sorting, and search |
| `test_cart.py` | Totals, removing an item, and checkout summary |
| `test_forms_and_navigation.py` | Contact form, login form, and main menu |
| `pr_report.py` | Turns results, the diff, and the description into one HTML page |
| `history.py` | Keeps recent results and finds flaky tests and slow pages |
| `visual.py` | Compares screenshots with the last run on `main` |
| `test_agent.py` | Tests the agent against a scripted stand-in for Claude |
| `test_cli.py` | Tests the command line tool |
| `test_mascot.py` | Tests the terminal moth |
| `test_uninstall.py` | Tests what uninstall deletes and refuses to delete |
| `test_installer.py` | Tests the setup progress and failure messages |
| `test_report.py` | Tests flaky detection, slow pages, and visual comparison |
| `lint.py` | Rejects comments, emojis, and components missing from this page |
| `dependabot.yml` | Opens weekly update pull requests |

## One pull request

```mermaid
sequenceDiagram
    participant Dev as Author
    participant CI as GitHub Actions
    participant B as Bazel
    participant Shop as Demo shop
    Dev->>CI: Open or update a pull request
    CI->>CI: Lint
    CI->>B: Run tests in three browsers, then Lightpanda
    B->>Shop: Drive the pages
    B-->>CI: Results and screenshots
    CI-->>Dev: Check result, comment, and HTML report
```

## The agent

```mermaid
sequenceDiagram
    participant U as User
    participant A as agent.py
    participant C as Claude
    participant S as Website
    U->>A: URL and scenario
    loop Until a verdict, at most 30 turns
        A->>C: Page snapshot
        C-->>A: Click, fill, check, or finish
        A->>S: Act on the page
    end
    A-->>U: Verdict, HTML report, and test file
```

## Decisions

| Decision | Reason | Cost |
|---|---|---|
| Passing test results are cached | Unchanged tests are not rerun | A change on the shop is missed until the daily uncached run |
| The agent runs its own loop | The browser runs beside the tests, on the same machine | This project maintains the loop |
| Agent history lives on the `pr-reports` branch | It must outlive the Actions cache to show cost over time | The agent workflow can write to the repository |
| The agent acts by role and label | Its steps can be saved as ordinary tests | Unlabelled controls are hard to reach |
| Every size and browser runs every test | Layout and engine bugs show up, as the hidden phone menu did | Twenty-four times the page visits to a shared site |
| Failed tests are not retried | Retries would hide flaky tests | A slow moment on the shop fails the check |
| History and baselines live in the Actions cache | The repository does not grow with every run | They are lost if unused for a week |
| Screenshots come from Chromium | One set keeps the report readable | Visual differences in other engines are not shown |
| Slow pages are judged against their own history | Each page has its own normal load time | Needs five earlier runs |
| Screenshots live on the `pr-reports` branch | A comment can only show images that have an address | The repository grows, and the workflow can write to it |
| Versions are locked with hashes | Runs are repeatable | Updates arrive as pull requests |
| Nothing is submitted to the shop | It is a shared site | Order and message delivery are untested |

## Limits

- The tests depend on a site this project does not control, so an outage fails the check.
- A cached pass says nothing about the shop today. A daily run at 06:23 UTC ignores the cache.
- Lightpanda does not render styles or images, so it cannot catch visual problems.
- Dependabot does not update `.bazelversion`; it follows the latest Bazel 9 release by itself.
