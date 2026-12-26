#!/bin/bash
# Prints the id of the Desktop builds run that passed for a commit, and waits if it is still going.
# Usage: scripts/tested-run.sh <commit>
set -euo pipefail
for attempt in $(seq 150); do
  # Only pushes, because a pull request from a fork must never be published.
  runs=$(gh api "repos/$GITHUB_REPOSITORY/actions/workflows/build.yml/runs?event=push&head_sha=$1&per_page=100" \
    --jq '.workflow_runs[] | "\(.id) \(.status) \(.conclusion)"')
  if id=$(grep -m1 ' completed success$' <<<"$runs"); then
    echo "id=${id%% *}"
    exit
  fi
  # A run that was pushed together with the tag can take a moment to appear.
  if [ "$attempt" -gt 4 ] && ! grep -qvE ' completed |^$' <<<"$runs"; then break; fi
  sleep 20
done
echo "Desktop builds has not passed for $1. Push the commit to a branch, wait for it to pass, then run this again." >&2
exit 1
