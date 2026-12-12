#!/usr/bin/env bash
# Makes the data a release leaves behind, for the upgrade test (tests/test_upgrade.py).
#
#   scripts/make-upgrade-snapshot.sh v0.11.0
#
# Checks the release out in a temporary worktree, runs tests/upgrade/make_snapshot.py with that
# release's code and its own locked dependencies, and writes tests/upgrade/<release>/. Run it for
# each release, after tagging it, and commit the folder. Needs uv and ffmpeg.
set -euo pipefail

release="${1:?Name the release, such as v0.11.0}"
repo="$(cd "$(dirname "$0")/.." && pwd)"
worktree="$(mktemp -d)/release"

git -C "$repo" worktree add --quiet --detach "$worktree" "$release"
trap 'git -C "$repo" worktree remove --force "$worktree"' EXIT

cd "$worktree"
SNAPSHOT_RELEASE="$release" PYTHONPATH="$worktree/src" \
    uv run --quiet --frozen python "$repo/tests/upgrade/make_snapshot.py" "$repo/tests/upgrade/$release"
