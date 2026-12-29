---
title: Commands
section: Reference
description: Every Mothlamp command and what you can type at the prompt.
---
## At the prompt

Run `mothlamp` with nothing after it, then type a test or one of these:

| Type | What it does |
|---|---|
| `everything` | Test the whole site |
| `r` | Run the last test again, or all the checks after `everything`, without Claude |
| `/site <address>` | Test another website |
| `/show` | Show or hide the browser |
| `/report` | Open the last report |
| `/learned` | What it remembers about this site |
| `/forget` | Erase those notes |
| `/history` | Time and cost of your runs |
| `/quit` | Leave |

## From the terminal

| Command | What it does |
|---|---|
| `mothlamp run <address> "<test>"` | Run one test. Add `--show` to watch |
| `mothlamp all <address>` | Test everything on a site |
| `mothlamp again` | Run the last test or checks again |
| `mothlamp history` | Time and cost of your runs |
| `mothlamp learned <address>` | What it remembers about a site |
| `mothlamp forget <address>` | Erase those notes |
| `mothlamp update` | Get the newest version |
| `mothlamp uninstall` | Remove Mothlamp |
| `mothlamp --version` | Show your version |

## Settings

| Variable | What it does |
|---|---|
| `ANTHROPIC_API_KEY` | Your key, so you are not asked for it |
| `MOTHLAMP_MODEL` | Use another Claude model |
| `MOTHLAMP_PASSWORD` | The password for running a saved test again |
| `MOTHLAMP_NO_UPDATE_CHECK` | Set to `1` to stop the daily check for updates |
| `MOTHLAMP_STILL` | Set to `1` to keep the moth still |
