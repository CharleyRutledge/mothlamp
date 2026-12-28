# System design

## Summary

Browser tests run against the public Bellatrix demo shop, in Chromium at eight screen sizes and in
Lightpanda. Bazel runs them, and each pull request gets one HTML report of what changed and what was
tested. A separate agent tests any site from a plain-English scenario.

## Components

```mermaid
flowchart LR
    PR[Pull request] --> CI[GitHub Actions: tests.yml]
    CI --> Lint[Lint: ruff, yamllint, lint.py]
    CI --> Bazel[Bazel test targets]
    Bazel --> Chromium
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
| `tests.yml` | Lints, tests both browsers, builds the report, comments, and optionally publishes |
| `agent.yml` | Runs the agent on demand with a URL and a scenario |
| `agent.py` | Lets Claude drive the browser, then writes a report and a replayable test |
| `BUILD.bazel` | One test target for each test file and screen size |
| `screens.bzl` | The screen sizes |
| `bazel_runner.py` | Starts pytest inside Bazel and chooses where results are written |
| `conftest.py` | Sets the screen size, switches to Lightpanda, and records results, screenshots, and accessibility |
| `tests/conftest.py` | Shared cart setup |
| `test_shop.py` | Product list, sorting, and search |
| `test_cart.py` | Totals, removing an item, and checkout summary |
| `test_forms_and_navigation.py` | Contact form, login form, and main menu |
| `pr_report.py` | Turns results, the diff, and the description into one HTML page |
| `history.py` | Keeps recent results and finds flaky tests |
| `visual.py` | Compares screenshots with the last run on `main` |
| `test_agent.py` | Tests the agent against a scripted stand-in for Claude |
| `test_report.py` | Tests flaky detection and visual comparison |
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
    CI->>B: Run tests in Chromium, then Lightpanda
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
| The agent acts by role and label | Its steps can be saved as ordinary tests | Unlabelled controls are hard to reach |
| Every size runs every test | Layout bugs show up, as the hidden phone menu did | Eight times the page visits |
| History and baselines live in the Actions cache | The repository does not grow with every run | They are lost if unused for a week |
| Two browsers | Chromium for fidelity and screenshots, Lightpanda as a light second engine | Tests run twice |
| Screenshots live on the `pr-reports` branch | A comment can only show images that have an address | The repository grows, and the workflow can write to it |
| Versions are locked with hashes | Runs are repeatable | Updates arrive as pull requests |
| Nothing is submitted to the shop | It is a shared site | Order and message delivery are untested |

## Limits

- The tests depend on a site this project does not control, so an outage fails the check.
- A cached pass says nothing about the shop today. A daily run at 06:23 UTC ignores the cache.
- Lightpanda does not render styles or images, so it cannot catch visual problems.
- Dependabot does not update `.bazelversion`; it follows the latest Bazel 9 release by itself.
