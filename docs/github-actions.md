---
title: GitHub Actions
section: Reference
description: Run Mothlamp on GitHub.
---
Fork the repository and add your key as a secret named `ANTHROPIC_API_KEY`. Then start a workflow from the
**Actions** tab.

| To | Start |
|---|---|
| Run one test | **Agent** |
| Test everything on several sites at once | **Everything**, with a list of addresses |
| Check how often the verdicts are right | **Score** |

To run the tests in `scenarios.json` every day, add the variable `RUN_SCENARIOS` with the value `true`.

<div class="note" markdown="1">
Runs in a public repository are public

Anyone can see what you type into these workflows, and their logs and reports. Each run is billed to your key.
</div>

## How it is built

The [system design](https://github.com/CharleyRutledge/mothlamp/blob/main/docs/system-design.md) describes every part,
and [how to contribute](https://github.com/CharleyRutledge/mothlamp/blob/main/CONTRIBUTING.md) explains changes.
