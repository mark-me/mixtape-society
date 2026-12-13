#!/usr/bin/env bash
# Makes the data a release leaves behind, for the upgrade test (tests/test_upgrade.py).
#
#   scripts/make-upgrade-snapshot.sh v0.12.0 HEAD   in the pull request that makes the release
#   scripts/make-upgrade-snapshot.sh v0.11.0        for a release that is tagged already
#
# Checks the code out in a temporary worktree (the commit given, or else the release's tag), runs
# tests/upgrade/make_snapshot.py with that code and its own locked dependencies, and writes
# tests/upgrade/<release>/. Commit the folder with the release: the upgrade test fails while the
# latest release in the changelog has none. Needs uv and ffmpeg.
set -euo pipefail

release="${1:?Name the release, such as v0.12.0}"
ref="${2:-$release}"
[[ "$release" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "Not a release name: $release" >&2; exit 1; }
repo="$(cd "$(dirname "$0")/.." && pwd)"
worktree="$(mktemp -d)/release"

git -C "$repo" worktree add --quiet --detach "$worktree" "$ref"
trap 'git -C "$repo" worktree remove --force "$worktree"' EXIT

cd "$worktree"
SNAPSHOT_RELEASE="$release" PYTHONPATH="$worktree/src" \
    uv run --quiet --frozen python "$repo/tests/upgrade/make_snapshot.py" "$repo/tests/upgrade/$release"
