#!/usr/bin/env bash
# Runs the browser tests as CI does: in a container with Ubuntu 26.04, on few CPUs and without
# a sound card. A test that passes on a fast desktop may fail there: run this before pushing a
# change to the player or its tests, and to look into a test that failed in CI.
#
#   scripts/browser-tests-like-ci.sh                     # Chromium and Firefox
#   scripts/browser-tests-like-ci.sh firefox             # one browser
#   scripts/browser-tests-like-ci.sh firefox -k crossfade -x   # and arguments for pytest
#
# CPUS sets the CPUs the container may use (default 2). The first run builds an image with the
# browsers and ffmpeg, for the Playwright version in uv.lock; later runs start in seconds.
# Traces of failed tests land in test-results/browser, as in a local run.
set -euo pipefail

repo=$(cd "$(dirname "$0")/.." && pwd)

browsers="chromium firefox"
case "${1:-}" in
    chromium | firefox) browsers=$1; shift ;;
    both) shift ;;
esac

playwright=$(awk '$0 == "name = \"playwright\"" { getline; gsub(/"/, "", $3); print $3; exit }' "$repo/uv.lock")
if [[ -z "$playwright" ]]; then
    echo "No Playwright version found in uv.lock" >&2
    exit 1
fi

image="mixtape-browser-tests:$playwright"
if ! docker image inspect "$image" > /dev/null 2>&1; then
    echo "Building $image (once for this Playwright version)..."
    docker build --tag "$image" - << EOF
FROM mcr.microsoft.com/playwright/python:v$playwright-resolute
RUN apt-get update \\
    && apt-get install -y --no-install-recommends ffmpeg libcairo2 rsync \\
    && rm -rf /var/lib/apt/lists/* \\
    && python3 -m pip install --no-cache-dir --break-system-packages uv==0.13.7
EOF
fi

traces="$repo/test-results/browser"
mkdir -p "$traces"

# The repository is mounted read-only and copied in, so the container leaves nothing behind
# but the traces. Downloads by uv, and the Python it installs, are kept in a volume.
docker run --rm --init --cpus="${CPUS:-2}" \
    --volume "$repo:/src:ro" \
    --volume "$traces:/traces" \
    --volume mixtape-browser-tests-uv:/root/.cache/uv \
    --env BROWSERS="$browsers" \
    --env HOST_ID="$(id -u):$(id -g)" \
    --env UV_PROJECT_ENVIRONMENT=/opt/venv \
    --env UV_PYTHON_INSTALL_DIR=/root/.cache/uv/python \
    --env UV_LINK_MODE=copy \
    --env MIXTAPE_TRACES=/traces \
    "$image" bash -c '
        rsync -a --exclude .git --exclude .venv --exclude node_modules --exclude test-results \
            --exclude collection-data --exclude docs-site /src/ /work/
        cd /work
        uv sync --locked --group browser --quiet
        status=0
        for browser in $BROWSERS; do
            echo "=== $browser"
            MIXTAPE_BROWSER=$browser uv run --locked --group browser python -m pytest tests/browser "$@" \
                || status=1
        done
        chown -R "$HOST_ID" /traces
        exit $status
    ' bash "$@"
