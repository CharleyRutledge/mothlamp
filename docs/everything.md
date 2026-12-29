---
title: Test everything
section: Guides
description: Let Mothlamp explore a site, plan the checks and run them all.
---
Type `everything` at the prompt, or run:

```bash
mothlamp all https://your-site.com --note "log in as jane with password secret123"
```

## What happens

1. It explores up to 40 pages of the site.
2. Claude plans a check for every feature it found, and shows the list with an estimated cost.
3. After you say yes, it runs each check and gives each its own verdict.
4. It records console errors, failed requests and the API calls the site makes.
5. It sends the site's own GET calls again to check they answer.

## Options

| Option | What it does |
|---|---|
| `--plan` | Show the plan and stop |
| `--checks 10` | Run only the 10 most important |
| `--pages 80` | Explore more pages |
| `--yes` | Run without asking |

## What it does not cover

- It does not sign in while exploring, so pages behind a login are planned only from your note.
- It does not send POST or DELETE calls again.
- It plans from what it sees while exploring. It never sees a full basket, for example, so ask for that yourself.

The report lists what was not covered.
