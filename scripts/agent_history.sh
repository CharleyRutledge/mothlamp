set -euo pipefail

action="$1"
folder="report/agent"
mkdir -p "$folder"

status=0
git ls-remote --exit-code --heads origin pr-reports >/dev/null || status=$?
if [ "$status" -ne 0 ]; then
  [ "$status" -eq 2 ] && [ "$action" = load ] && exit 0
  exit "$status"
fi
git fetch --depth=1 origin pr-reports

if [ "$action" = load ]; then
  if git cat-file -e FETCH_HEAD:agent/history.jsonl 2>/dev/null; then
    git show FETCH_HEAD:agent/history.jsonl >"$folder/history.jsonl"
  fi
  exit 0
fi

[ -f "$folder/history.jsonl" ] || exit 0
branch="$RUNNER_TEMP/agent-history"
git worktree add --detach "$branch" FETCH_HEAD
mkdir -p "$branch/agent"
cp "$folder/history.jsonl" "$folder/history.md" "$branch/agent/"
mkdir -p "$branch/agent/recordings"
for recording in "$folder"/recording.gif "$folder"/*/recording.gif; do
  [ -f "$recording" ] || continue
  name=$(basename "$(dirname "$recording")")
  [ "$name" = agent ] && name=latest
  cp "$recording" "$branch/agent/recordings/$name.gif"
done
cd "$branch"
git add -A
git -c user.name="github-actions[bot]" \
  -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
  commit -m "Agent run history"
for attempt in 1 2 3; do
  git push origin HEAD:pr-reports && exit 0
  git pull --rebase origin pr-reports
done
echo "Could not save the history after $attempt attempts." >&2
exit 1
