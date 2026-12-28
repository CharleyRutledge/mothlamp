set -euo pipefail

title="$1"
body="See $2"
number=$(gh api "repos/$GITHUB_REPOSITORY/issues?state=open&per_page=100" \
  --jq "[.[] | select(.title == \"$title\")][0].number // empty")
if [ -n "$number" ]; then
  gh api "repos/$GITHUB_REPOSITORY/issues/$number/comments" -f body="$body" --silent
else
  gh api "repos/$GITHUB_REPOSITORY/issues" -f title="$title" -f body="$body" --silent
fi
