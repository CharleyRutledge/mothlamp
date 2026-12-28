set -euo pipefail

main() {
  local repo="${MOTHLAMP_REPO:-https://github.com/CharleyRutledge/mothlamp.git}"
  local home="${MOTHLAMP_HOME:-$HOME/.mothlamp}"
  local bin="${MOTHLAMP_BIN:-$HOME/.local/bin}"

  echo "Installing Mothlamp"
  command -v git >/dev/null || fail "Mothlamp needs git."
  python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null ||
    fail "Mothlamp needs Python 3.11 or newer: https://www.python.org/downloads/"

  if [ -d "$home/.git" ]; then
    git -C "$home" pull --ff-only --quiet
  else
    git clone --quiet "$repo" "$home"
  fi
  mkdir -p "$bin"
  printf '#!/bin/sh\nMOTHLAMP_COMMAND=mothlamp MOTHLAMP_LAUNCHER="$0" exec python3 "%s/scripts/cli.py" "$@"\n' "$home" >"$bin/mothlamp"
  chmod +x "$bin/mothlamp"
  MOTHLAMP_COMMAND=mothlamp python3 "$home/scripts/cli.py" setup

  case ":$PATH:" in
  *":$bin:"*) echo "Type: mothlamp" ;;
  *) printf '\nAdd this line to your shell profile, open a new terminal, then type mothlamp:\n  export PATH="%s:$PATH"\n' "$bin" ;;
  esac
}

fail() {
  echo "$1" >&2
  exit 1
}

main
