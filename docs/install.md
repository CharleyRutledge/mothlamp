---
title: Install
section: Get started
description: Install, update and remove Mothlamp on macOS, Linux and Windows.
---
<div class="note" markdown="1">
What you need

git, Python 3.11 or newer, and an [Anthropic API key](https://platform.claude.com/).
</div>

## macOS, Linux or WSL

```bash
curl -fsSL https://raw.githubusercontent.com/CharleyRutledge/mothlamp/main/install.sh | bash
```

## Windows

Run this in PowerShell:

```powershell
irm https://raw.githubusercontent.com/CharleyRutledge/mothlamp/main/install.ps1 | iex
```

## Your API key

Mothlamp asks for the key when it first needs it, and asks again if the key is refused. The key is not saved. To
stop being asked, set `ANTHROPIC_API_KEY` in your terminal.

## Update

```bash
mothlamp update
```

Running the install line again also updates, and does not leave a second copy. Mothlamp checks GitHub once a day and
tells you when there is a new version. Set `MOTHLAMP_NO_UPDATE_CHECK` to `1` to stop that.

## Remove

```bash
mothlamp uninstall
```

This removes the program, the command, your reports and the browsers it downloaded. It lists what it will delete
and asks first. Add `--keep-browsers` to leave the browsers.
