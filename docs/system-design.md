# Mothlamp system design

## Summary

Mothlamp tests any website from a plain-English scenario: Claude drives a browser, checks the result, and saves
the steps as a test. Unit tests check Mothlamp itself. Bazel runs them, and each pull request gets one HTML report
of what changed and what was tested.

## Components

```mermaid
flowchart LR
    PR[Pull request] --> CI[GitHub Actions: tests.yml]
    CI --> Lint[Lint: ruff, yamllint, lint.py]
    CI --> Bazel[Bazel unit test targets]
    Bazel --> Results[results.json per target]
    Results --> Report[pr_report.py]
    Report --> HTML[HTML report]
    HTML --> Comment[PR comment]
```

| Component | Purpose |
|---|---|
| `tests.yml` | Lints, runs the unit tests, builds the report, and comments |
| `everything.yml` | Tests everything on a list of sites at once; red only if Mothlamp cannot finish, not if a site fails a check |
| `score.yml` | Runs ten checks with known answers, to see how often the verdict is right |
| `automerge.yml` | Merges your and Dependabot's pull requests once Tests and Install pass |
| `release.yml` | Publishes the version in `VERSION`, once `main` is green |
| `agent.yml` | Runs the agent on demand, or the scenario list daily |
| `scenarios.json` | The scenarios the agent runs when none is given |
| `docs/shop` | An example shop with four deliberate bugs. The Agent and Everything workflows serve it at `http://localhost:8000/shop/` |
| `docs/_layouts`, `docs/_data`, `docs/assets` | The design, menu and search of the documentation site, which GitHub Pages builds from the Markdown pages in `docs` |
| `docs/sample-report` | A real report on that shop, with each picture stored once |
| `score.py` | Scores a model against checks with known answers |
| `usage.py` | Estimates the cost of each agent run and builds the history of all runs |
| `agent_history.sh` | Loads and saves that history, and the latest recordings, on the `pr-reports` branch |
| `alert.sh` | Opens or updates an issue when a daily run fails |
| `cli.py` | The `mothlamp` command: setup, live agent runs, history, and uninstall |
| `mascot.py` | The still moth and lamp, and the small moth shown while the agent works |
| `install.sh`, `install.ps1` | One-line install on macOS, Linux and Windows |
| `install.yml` | Runs both installers and uninstall on the three systems for every change |
| `audit.py` | Test everything: explores the site, plans checks, runs them and tests its APIs |
| `watch.py` | Records console errors, failed requests and API calls |
| `uninstall.py` | Removes an installed copy, and refuses to delete a cloned one |
| `update.py` | Checks for a newer version and downloads it |
| `vault.py` | Keeps passwords and tokens out of everything that is saved or printed |
| `limits.py` | Decides what is the site under test, and stops paying, ordering and unasked deleting |
| `look.py` | How the reports look, in light and dark |
| `lessons.py` | Remembers how to get around each site |
| `installer.py` | The progress bar shown while setup installs packages and the browser |
| `agent.py` | Lets Claude drive the browser, then writes a report and a replayable test |
| `BUILD.bazel` | One test target for each unit test file |
| `bazel_runner.py` | Starts pytest inside Bazel and chooses where results are written |
| `conftest.py` | Records the test results for the report |
| `pr_report.py` | Turns results, the diff, and the description into one HTML page |
| `test_audit.py` | Tests exploring, planning, and API testing on a stand-in site |
| `test_agent.py` | Tests the agent against a scripted stand-in for Claude |
| `test_cli.py` | Tests the command line tool |
| `test_mascot.py` | Tests the terminal moth |
| `test_update.py` | Tests noticing and downloading a new version |
| `test_usage.py` | Tests cost estimates and damaged history |
| `test_vault.py` | Tests what is hidden and that a replay can still use it |
| `test_limits.py` | Tests which controls and requests are stopped |
| `test_safety.py` | Tests redirects, stopped steps and saved tests against local websites |
| `test_lessons.py` | Tests what is remembered and what is left out |
| `test_uninstall.py` | Tests what uninstall deletes and refuses to delete |
| `test_installer.py` | Tests the setup progress and failure messages |
| `lint.py` | Rejects comments, emojis, and components missing from this page |
| `dependabot.yml` | Opens weekly update pull requests |

## One pull request

```mermaid
sequenceDiagram
    participant Dev as Author
    participant CI as GitHub Actions
    participant B as Bazel
    Dev->>CI: Open or update a pull request
    CI->>CI: Lint
    CI->>B: Run the unit tests
    B-->>CI: Results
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
| Passing test results are cached | Unchanged tests are not rerun | A run started by hand is needed to force them |
| The agent runs its own loop | The browser runs beside it, on the same machine | This project maintains the loop |
| Agent history lives on the `pr-reports` branch | It must outlive the Actions cache to show cost over time | The agent workflow can write to the repository |
| The agent acts by role and label | Its steps can be saved as ordinary tests | Unlabelled controls are hard to reach |
| Versions are locked with hashes | Runs are repeatable | Updates arrive as pull requests |

## Limits

- The agent tests use a scripted stand-in for Claude, so they do not show how Claude itself behaves.
- Dependabot does not update `.bazelversion`; it follows the latest Bazel 9 release by itself.
