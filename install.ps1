& {
    $ErrorActionPreference = "Stop"
    $repo = if ($env:MOTHLAMP_REPO) { $env:MOTHLAMP_REPO } else { "https://github.com/CharleyRutledge/mothlamp.git" }
    $target = if ($env:MOTHLAMP_HOME) { $env:MOTHLAMP_HOME } else { Join-Path $env:LOCALAPPDATA "mothlamp\app" }
    $bin = if ($env:MOTHLAMP_BIN) { $env:MOTHLAMP_BIN } else { Join-Path $env:LOCALAPPDATA "mothlamp\bin" }

    Write-Host "Installing Mothlamp"
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
        throw "Mothlamp needs git: https://git-scm.com/downloads/win"
    }
    $python = Get-Command python -ErrorAction SilentlyContinue
    if ($python) { & $python.Source -c "import sys; sys.exit(sys.version_info < (3, 11))" }
    if (-not $python -or $LASTEXITCODE -ne 0) {
        throw "Mothlamp needs Python 3.11 or newer: https://www.python.org/downloads/"
    }

    if (Test-Path (Join-Path $target ".git")) {
        git -C $target fetch --tags --quiet
        if ($LASTEXITCODE -ne 0) { throw "Could not download Mothlamp." }
        $release = git -C $target tag --list "v[0-9]*" --sort=-v:refname | Select-Object -First 1
        if ($release) {
            git -C $target merge-base --is-ancestor $release HEAD
            if ($LASTEXITCODE -ne 0) { git -C $target checkout --quiet --detach $release }
        } else {
            git -C $target pull --ff-only --quiet
        }
    } else {
        git clone --quiet $repo $target
        if ($LASTEXITCODE -ne 0) { throw "Could not download Mothlamp." }
        $release = git -C $target tag --list "v[0-9]*" --sort=-v:refname | Select-Object -First 1
        if ($release) { git -C $target checkout --quiet --detach $release }
    }
    if ($LASTEXITCODE -ne 0) { throw "Could not download Mothlamp." }

    New-Item -ItemType Directory -Force -Path $bin | Out-Null
    $cli = Join-Path $target "scripts\cli.py"
    $launcher = "@echo off`r`nsetlocal`r`nset MOTHLAMP_COMMAND=mothlamp`r`nset `"MOTHLAMP_LAUNCHER=%~f0`"`r`n`"$($python.Source)`" `"$cli`" %*`r`n"
    Set-Content -Path (Join-Path $bin "mothlamp.cmd") -Value $launcher -Encoding Default -NoNewline

    $env:MOTHLAMP_COMMAND = "mothlamp"
    & $python.Source $cli setup
    if ($LASTEXITCODE -ne 0) { throw "Setup failed." }

    $saved = [Environment]::GetEnvironmentVariable("Path", "User")
    if (($saved -split ";") -notcontains $bin) {
        [Environment]::SetEnvironmentVariable("Path", "$saved;$bin", "User")
    }
    if (($env:Path -split ";") -notcontains $bin) { $env:Path = "$env:Path;$bin" }
    if ($PSCommandPath) {
        Write-Host "Open a new PowerShell window, then type: mothlamp"
    } else {
        Write-Host "Type: mothlamp"
    }
}
