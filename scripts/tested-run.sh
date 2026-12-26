#!/bin/bash
# Prints the id of the Desktop builds run that passed for a commit, and waits if it is still going.
# Usage: scripts/tested-run.sh <commit>
set -euo pipefail
api=repos/$GITHUB_REPOSITORY/actions
reruns=0
for attempt in $(seq 300); do
  # Only pushes, because a pull request from a fork must never be published.
  runs=$(gh api "$api/workflows/build.yml/runs?event=push&head_sha=$1&per_page=100" \
    --jq '.workflow_runs[] | "\(.id) \(.status) \(.conclusion)"')
  if id=$(grep -m1 ' completed success$' <<<"$runs"); then
    echo "id=${id%% *}"
    exit
  fi
  # A run that was pushed together with the tag can take a moment to appear.
  if [ "$attempt" -gt 4 ] && ! grep -qvE ' completed |^$' <<<"$runs"; then
    id=$(grep -m1 ' completed failure$' <<<"$runs") || break
    id=${id%% *}
    # GitHub cancels a job that gets no runner for 15 minutes, which happens with
    # macOS. Such a job has no steps. Any other failure is a real one.
    real=$(gh api "$api/runs/$id/jobs?per_page=100" --jq \
      '[.jobs[] | select(.conclusion | IN("success", "skipped") | not) | select(.conclusion != "cancelled" or (.steps | length) > 0)] | length')
    if [ "$real" != 0 ] || [ "$reruns" = 5 ]; then break; fi
    reruns=$((reruns + 1))
    echo "No runner was free for some jobs in run $id. Starting them again." >&2
    gh api -X POST "$api/runs/$id/rerun-failed-jobs" >/dev/null
    sleep 40
  fi
  sleep 20
done
echo "Desktop builds has not passed for $1. Push the commit, wait for it to pass, then run this again." >&2
exit 1
