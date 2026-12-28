# System design

## Summary

Browser tests run against the public Bellatrix demo shop, first in Chromium and then in Lightpanda.
Bazel runs them, and each pull request gets one HTML report of what changed and what was tested.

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
    Report --> HTML[HTML report]
    Report --> Shots[pr-reports branch: screenshots]
    HTML --> Comment[PR comment]
    Shots --> Comment
```

| Component | Purpose |
|---|---|
| `tests.yml` | Lints, tests both browsers, builds the report, and comments on the pull request |
| `BUILD.bazel` | One test target for each `tests/test_*.py` file |
| `bazel_runner.py` | Starts pytest inside Bazel and chooses where results are written |
| `conftest.py` | Switches to Lightpanda and records results and screenshots |
| `tests/conftest.py` | Shared cart setup |
| `test_shop.py` | Product list, sorting, and search |
| `test_cart.py` | Totals, removing an item, and checkout summary |
| `test_forms_and_navigation.py` | Contact form, login form, and main menu |
| `pr_report.py` | Turns results, the diff, and the description into one HTML page |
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

## Decisions

| Decision | Reason | Cost |
|---|---|---|
| Passing test results are cached | Unchanged tests are not rerun | A change on the shop is missed until the daily uncached run |
| Two browsers | Chromium for fidelity and screenshots, Lightpanda as a light second engine | Tests run twice |
| Screenshots live on the `pr-reports` branch | A comment can only show images that have an address | The repository grows, and the workflow can write to it |
| Versions are locked with hashes | Runs are repeatable | Updates arrive as pull requests |
| Nothing is submitted to the shop | It is a shared site | Order and message delivery are untested |

## Limits

- The tests depend on a site this project does not control, so an outage fails the check.
- A cached pass says nothing about the shop today. A daily run at 06:23 UTC ignores the cache.
- Lightpanda does not render styles or images, so it cannot catch visual problems.
- Dependabot does not update `.bazelversion`; it follows the latest Bazel 9 release by itself.
