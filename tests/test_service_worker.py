"""Tests for the service worker: it caches everything a saved player page needs offline.

A file missing from its lists only shows up offline, and then as a player that does not start:
one module that fails to load stops every module that imports it.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path, PurePosixPath

import pytest

from musiclib._extractor import SUPPORTED_EXTS

SRC = Path(__file__).parent.parent / "src"
STATIC = SRC / "static"
SERVICE_WORKER = (SRC / "service-worker.js").read_text()
PLAYER_TEMPLATES = [SRC / "templates" / "base.html", SRC / "templates" / "play_mixtape.html"]

_IMPORT = re.compile(r"""(?:import|export)\s[^'"]*?from\s*['"]([^'"]+)['"]|import\s*\(?\s*['"]([^'"]+)['"]""")
_STATIC_PATH = re.compile(r"""['"`](/static/[^'"`$]+)['"`]""")
_CSS_URL = re.compile(r"""url\(\s*['"]?([^'")]+)""")


def _listed(name: str) -> list[str]:
    block = re.search(rf"const {name} = \[(.*?)\];", SERVICE_WORKER, re.DOTALL)
    assert block, f"{name} not found in service-worker.js"
    return re.findall(r"'([^']+)'", block.group(1))


def _references(path: str) -> list[str]:
    """The /static/ paths a file asks for: imports and paths in scripts, url() in styles."""
    if path.endswith(".js"):
        text = (STATIC / path).read_text()
        refs = [a or b for a, b in _IMPORT.findall(text)] + _STATIC_PATH.findall(text)
    elif path.endswith(".css"):
        text = (STATIC / path).read_text()
        refs = [u for u in _CSS_URL.findall(text) if not u.startswith(("data:", "http", "#"))]
    else:
        return []
    found = []
    for ref in refs:
        if ref.startswith("/static/"):
            found.append(ref.removeprefix("/static/"))
        elif ref.startswith("."):
            found.append(str((STATIC / path).parent.joinpath(ref).resolve().relative_to(STATIC.resolve())))
    return found


def _player_page_files() -> set[str]:
    """Every file under /static/ the player page loads, following imports from the templates."""
    templates = "".join(t.read_text() for t in PLAYER_TEMPLATES)
    to_visit = re.findall(r"""url_for\(\s*'static',\s*filename='([^']+)'\s*\)""", templates)
    seen: set[str] = set()
    while to_visit:
        path = str(PurePosixPath(to_visit.pop()))
        if path not in seen:
            seen.add(path)
            if (STATIC / path).is_file():
                to_visit.extend(_references(path))
    return seen


def test_static_assets_exist():
    # One missing file fails the install, and the worker would never activate.
    missing = [p for p in _listed("STATIC_ASSETS") if not (STATIC / p.removeprefix("/static/")).is_file()]
    assert not missing, f"Listed in STATIC_ASSETS but not in src/static: {missing}"


def test_static_assets_cover_the_player_page():
    listed = {p.removeprefix("/static/") for p in _listed("STATIC_ASSETS")}
    missing = sorted(_player_page_files() - listed)
    assert not missing, f"The player page loads these, but STATIC_ASSETS does not cache them: {missing}"


def test_cdn_assets_are_the_urls_the_player_page_loads():
    # The page asks for exact URLs: another version of a library is never served from the cache.
    templates = "".join(t.read_text() for t in PLAYER_TEMPLATES)
    loaded = set(re.findall(r"""(?:src|href)="(https://cdn\.jsdelivr\.net/[^"]+)\"""", templates))
    assert set(_listed("CDN_ASSETS")) == loaded


def test_the_security_policy_lets_the_service_worker_fetch_the_cdn_files():
    # It fetches them with fetch(), which the service worker's own policy checks against connect-src
    from security import _REPORTED_POLICY

    connect = next(d for d in _REPORTED_POLICY.split("; ") if d.startswith("connect-src "))
    hosts = {re.match(r"https://[^/]+", url).group(0) for url in _listed("CDN_ASSETS")}
    assert hosts <= set(connect.split()[1:]), connect


# The audio handling runs in node, with stand-ins for the cache and the network. Each scenario
# prints what came of it as JSON.
_AUDIO_HARNESS = r"""
const vm = require("node:vm");
const fs = require("node:fs");
const [source, scenario, ext = ".flac"] = process.argv.slice(1);
const TRACK = `https://mixtape.test/play/Sam%20Cooke/Live/01${ext}?quality=medium`;

const cut = () => new Response(new ReadableStream({
    start(controller) { controller.error(new DOMException("The operation was aborted.", "AbortError")); }
}), { status: 200, headers: { "Content-Type": "audio/flac" } });
const file = () => new Response(new Uint8Array(1000), { status: 200, headers: { "Content-Type": "audio/flac" } });
const offline = () => Promise.reject(new TypeError("NetworkError when attempting to fetch resource."));

const setup = {
    // handleAudioRequest: the range cannot be fetched, nor anything after
    "offline": { kept: [], network: offline },
    // handleAudioRequest: the file in the cache can no longer be read
    "unreadable": { kept: [TRACK], stored: cut, network: offline },
    // The fetch handler, for a track that is not kept, online
    "not-kept": { kept: [], network: async () => file() },
    // ... for a track that is kept
    "kept": { kept: [TRACK], stored: file, network: offline },
    // ... for a track that is not kept, offline
    "not-kept-offline": { kept: [], network: offline, online: false },
    // ... just after the worker starts, before it knows what it keeps
    "starting": { kept: [TRACK], stored: file, network: offline, slowKeys: true },
}[scenario];

const fetched = [];
const stored = new Map(setup.kept.map((url) => [url, setup.stored]));
let releaseKeys;
const cache = {
    keys: () => {
        const keys = setup.kept.map((url) => new Request(url));
        return setup.slowKeys ? new Promise((resolve) => { releaseKeys = () => resolve(keys); }) : Promise.resolve(keys);
    },
    match: async (key) => (stored.has(key) ? stored.get(key)() : undefined),
    put: async (key) => { stored.set(typeof key === "string" ? key : key.url, file); },
    delete: async (key) => stored.delete(key),
};
const listeners = {};
const context = vm.createContext({
    self: {
        addEventListener: (type, listener) => { listeners[type] = listener; },
        location: { origin: "https://mixtape.test" },
        navigator: { onLine: setup.online !== false },
    },
    caches: { open: async () => cache },
    fetch: (request, init) => {
        fetched.push({ url: typeof request === "string" ? request : request.url, range: typeof request === "string" ? null : request.headers.get("Range") });
        return setup.network(request, init);
    },
    console: { log() {}, warn() {}, error() {} },
    URL, Request, Response, Headers, ReadableStream, DOMException, Map, Set, Date,
});
vm.runInContext(fs.readFileSync(source, "utf8"), context);
const ranged = (range = "bytes=0-") => new Request(TRACK, { headers: { Range: range } });

async function dispatch(request) {
    const waits = [];
    let answer = null;
    listeners.fetch({ request, respondWith: (p) => { answer = p; }, waitUntil: (p) => waits.push(p) });
    const response = answer && await answer;
    return { answered: !!answer, status: response && response.status, waits };
}

(async () => {
    if (scenario === "offline" || scenario === "unreadable") {
        await new Promise((resolve) => setTimeout(resolve));
        const response = await context.handleAudioRequest(ranged()).catch((e) => ({ status: `failed ${e.name}` }));
        return { status: response.status };
    }
    await new Promise((resolve) => setTimeout(resolve));
    if (scenario === "starting") {
        const first = await Promise.race([dispatch(ranged("bytes=100-199")), new Promise((r) => setTimeout(() => r("waiting"), 50))]);
        releaseKeys();
        const result = first === "waiting" ? { answered: "waiting" } : first;
        return { answered: result.answered, status: result.status, fetched };
    }
    const first = await dispatch(ranged());
    const second = await dispatch(ranged("bytes=500-"));
    await Promise.all([...first.waits, ...second.waits]);
    return { answered: [first.answered, second.answered], status: [first.status, second.status], fetched, kept: stored.has(TRACK) };
})().then((result) => process.stdout.write(JSON.stringify(result)));
"""


def _run_audio(scenario: str, ext: str = ".flac") -> dict:
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    result = subprocess.run(
        [node, "-e", _AUDIO_HARNESS, str(SRC / "service-worker.js"), scenario, ext],
        capture_output=True, text=True, check=True, timeout=30,
    )
    return json.loads(result.stdout)


@pytest.mark.parametrize("scenario", ["offline", "unreadable"])
def test_an_audio_request_that_fails_still_gets_a_response(scenario):
    # If its promise fails, the browser reports an unexpected error in the service worker, and
    # the player gets nothing
    assert _run_audio(scenario) == {"status": 503}


def test_a_part_of_a_track_not_kept_is_left_to_the_browser_and_the_track_kept_once():
    # The browser asks the server for the part, so a request the player breaks off when it seeks
    # is not one the service worker answered; the whole track is fetched once, to keep it
    result = _run_audio("not-kept")

    assert result["answered"] == [False, False]
    assert result["fetched"] == [{"url": "https://mixtape.test/play/Sam%20Cooke/Live/01.flac?quality=medium", "range": None}]
    assert result["kept"] is True


def test_a_part_of_a_kept_track_comes_from_the_cache():
    result = _run_audio("kept")

    assert result["answered"] == [True, True]
    assert result["status"] == [206, 206]
    assert result["fetched"] == []


def test_offline_the_service_worker_answers_a_part_of_a_track_not_kept():
    # The browser would fail on its own; the worker answers, if only that it is unavailable
    result = _run_audio("not-kept-offline")

    assert result["answered"] == [True, True]
    assert result["status"] == [503, 503]


def test_before_it_knows_what_it_keeps_the_service_worker_answers_from_the_cache():
    # Just after it starts (as it does after it was idle), a kept track must still play offline
    result = _run_audio("starting")

    assert result == {"answered": True, "status": 206, "fetched": []}


_RANGE_HARNESS = r"""
const vm = require("node:vm");
const fs = require("node:fs");
const [source, ranges] = process.argv.slice(1);
const context = vm.createContext({
    self: { addEventListener() {}, location: { origin: "https://mixtape.test" }, navigator: { onLine: true } },
    caches: { open: async () => ({ keys: async () => [] }) },
    console: { log() {}, warn() {}, error() {} },
    URL, Request, Response, Headers, Map, Set, Date,
});
vm.runInContext(fs.readFileSync(source, "utf8"), context);
const file = () => new Response(new Uint8Array(1000), { status: 200, headers: { "Content-Type": "audio/flac" } });
Promise.all(JSON.parse(ranges).map(async (range) => {
    const response = await context.createRangeResponse(file(), range);
    return [response.status, response.headers.get("Content-Range")];
})).then((answers) => process.stdout.write(JSON.stringify(answers)));
"""

_RANGES = [
    "bytes=0-",
    "bytes=100-199",
    "bytes=0-0",
    "bytes=999-",
    "bytes=900-1999",
    "bytes=-500",
    "bytes=-1000",
    "bytes=-2000",
    "bytes=-0",
    "bytes=1000-",
    "bytes=200-100",
    "bytes=0-99,200-299",
    "bytes=abc",
    "items=0-99",
]


def _server_answer(range_header: str) -> list:
    from werkzeug.exceptions import RequestedRangeNotSatisfiable
    from werkzeug.test import EnvironBuilder
    from werkzeug.wrappers import Request, Response

    request = Request(EnvironBuilder(headers={"Range": range_header}).get_environ())
    response = Response(bytes(1000))
    try:
        response.make_conditional(request, accept_ranges=True, complete_length=1000)
    except RequestedRangeNotSatisfiable as error:
        response = error.get_response()
    return [response.status_code, response.headers.get("Content-Range")]


def test_the_service_worker_answers_a_part_of_a_kept_track_as_the_server_does():
    # Offline the player gets the same parts it gets online: an end past the file is cut to it,
    # and the last bytes of the track are what was asked for, not the whole track
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    result = subprocess.run(
        [node, "-e", _RANGE_HARNESS, str(SRC / "service-worker.js"), json.dumps(_RANGES)],
        capture_output=True, text=True, check=True, timeout=30,
    )

    assert dict(zip(_RANGES, json.loads(result.stdout))) == {r: _server_answer(r) for r in _RANGES}


@pytest.mark.parametrize("ext", sorted(SUPPORTED_EXTS))
def test_a_track_in_every_format_the_library_reads_is_kept_and_plays_offline(ext):
    # The worker takes a track by its extension: one it doesn't know goes past it, so it is
    # neither kept when played nor answered from what Download for offline kept
    played = _run_audio("not-kept", ext)
    kept = _run_audio("kept", ext)

    assert played["kept"] is True
    assert kept["status"] == [206, 206]


def test_the_service_worker_takes_the_formats_the_library_reads_for_tracks():
    block = re.search(r"const audioExtensions = \[(.*?)\];", SERVICE_WORKER, re.DOTALL)
    assert block, "audioExtensions not found in service-worker.js"
    assert set(re.findall(r"'([^']+)'", block.group(1))) == SUPPORTED_EXTS
