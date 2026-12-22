---
icon: lucide/git-pull-request
---

![Contributing](../images/contributing.png){ align=right width="90" }

# Contributing

Interested in helping out? Here's how things work.

## 🤝 Ways to Contribute

**Share ideas** - Open a [discussion](https://github.com/mark-me/mixtape-society/discussions) or comment on existing ones. All suggestions welcome, even half-baked ones.

**Report bugs** - Check the [known issues](known-issues.md) first, then [open an issue](https://github.com/mark-me/mixtape-society/issues/new/choose) with the **Bug** form. It asks what goes wrong, who notices it, where in the app, and your version and setup.

**Improve documentation** - Typos, unclear explanations, missing info—all fair game. Docs live in the `docs-site/docs` folder.

**Code contributions** - Check [good first issue](https://github.com/mark-me/mixtape-society/labels/good%20first%20issue) tags or the [roadmap](roadmap.md) for things I'm planning to work on.

## 🧭 Before You Start

If you're thinking of tackling something substantial (new feature, big refactor), open an issue or discussion first. Saves everyone time if the direction doesn't fit the project.

Read the [decisions](decisions.md) too: they say what the app won't do. A change that clashes with one isn't refused outright, but the pull request has to say so, and the decision gets reconsidered first. The pull request template asks about it.

## 🛠️ Development Setup

### Using Docker (Recommended)

See [Docker Development guide](../development/deployment.md) for full instructions.

### Local Development

```bash
git clone https://github.com/mark-me/mixtape-society.git
cd mixtape-society
uv sync

# Create a .env with your MUSIC_ROOT and PASSWORD (see the guide below)
uv run python -m app
```

First run will index your music library.

See [the `.env` file](../development/intro.md#env) for what goes in it, and the [Local Development guide](../development/deployment.md) for more details.

## 🎨 Code Style

Nothing strict, but:
- Keep it readable
- Add docstrings for non-obvious functions
- Follow existing patterns in the codebase
- Run basic tests if you're changing core functionality

If something's unclear, just ask.

## 🔀 Pull Request Process

1. Fork the repo
2. Create a branch (`git checkout -b feature/thing`)
3. Make your changes
4. Commit with a clear message
5. Push and open a PR

I'll review when I can. Might ask for changes, might take a while—this is a side project.

## 🗂️ Project Organization

The [Mixtape Society project](https://github.com/users/mark-me/projects/3) shows every feature and known issue by status and release:

- **Backlog** - Not started; a feature is on the [roadmap](roadmap.md), a bug on the [known issues](known-issues.md) page
- **Ready** - Designed, ready to build
- **In progress** - Being built
- **In review** - In a pull request
- **Done** - On `master`, or fixed (see the [changelog](changelog.md))

The milestones are the releases on the [roadmap](roadmap.md). An issue made with the **Bug** or **Feature** form lands on the board by itself. A pull request names its issue with `Closes #...`, so merging it closes the issue and moves it to **Done**.

## 🎯 What Gets Prioritized

Roughly in this order:

1. Bug fixes (especially breaking ones)
2. Features that align with project goals (see [About](about.md))
3. Community interest (reactions, comments on issues)
4. Maintainer availability (aka: when I have time)

## 🧪 Testing

Basic manual testing is fine for most changes. If you're modifying core components (musiclib, audio caching, database), please test thoroughly:

- Try it with your own music library
- Test edge cases (empty folders, weird filenames, large libraries)
- Check it doesn't break existing features

The automated checks run on every pull request and before every Docker image. Run them locally with:

```bash
uv run python -m ruff check src tests
uv run python -m pytest
```

The tests start the app on empty temporary directories, so they never touch your own music or data.

`tests/test_upgrade.py` checks that an update doesn't break what you have. Each folder in `tests/upgrade` holds the data one release left behind:

- a small music library
- the data folder, without its caches
- a backup made by that release
- what that release showed (`expected.json`)

The test starts this version of the app on a copy of each folder. It checks that:

- every mixtape opens and plays as it did, with the same tracks, liner notes and cover
- the gift preferences are kept
- the release's backup restores a deleted mixtape and the preferences

A change to how a mixtape or a preference is stored fails the test until it comes with a migration.

The test also fails while the latest release in the changelog has no folder. Make it in the pull request that makes the release, once its changes are committed: the script uses the last commit. Then commit the folder too (this needs ffmpeg):

```bash
scripts/make-upgrade-snapshot.sh v0.12.0 HEAD
```

The browser tests in `tests/browser` drive a real browser through the main flows: playing, skipping and seeking, playing on to the next track, playing offline, and sharing a mixtape as a link or a gift. They start the app with a mixtape of three short tracks that ffmpeg makes, so ffmpeg must be installed. They don't run with the other tests; ask for them by name:

```bash
uv sync --group browser
uv run python -m playwright install chromium firefox
uv run python -m pytest tests/browser                          # in Chromium
MIXTAPE_BROWSER=firefox uv run python -m pytest tests/browser  # in Firefox
```

The pages load their libraries, such as Bootstrap and marked, from a CDN. The browser tests answer those requests from copies in `tests/browser/cdn`, so an outage of the CDN doesn't fail them; Google's Cast library is left out. In Firefox the service worker's requests go through a small proxy in the tests that answers from the same copies, as Firefox doesn't let a test answer for a service worker directly; it needs `openssl` to make a certificate for the run. When you add a CDN library to a page or change its version, put the file in `tests/browser/cdn` under its address: `tests/test_cdn_copies.py` names a file that is missing, and checks each copy against the page's `integrity` hash.

Pull requests run them in both browsers, unless a pull request changes only the documentation (files in `docs-site/` and Markdown files at the top of the repository): then the browser jobs leave their steps out, and the other tests still run. CI is slower than a desktop and its Firefox has no sound card, so a test that passes on your machine may fail there. Before you push a change to the player or its tests, run them as CI does, in a container (this needs Docker):

```bash
scripts/browser-tests-like-ci.sh                  # Chromium and Firefox
scripts/browser-tests-like-ci.sh firefox -k crossfade
```

A test that fails leaves a trace in `test-results/browser`: the page at every step, with its console and requests. In CI the traces are kept with the run, as the artifact `browser-traces-<browser>`. Open one with:

```bash
uv run python -m playwright show-trace test-results/browser/<test>.zip
```

The docstring of `tests/browser/conftest.py` lists what to keep in mind when you write a browser test, learned from tests that passed locally and failed in CI.

Pull requests are also checked for security:

- **CodeQL** follows untrusted input through the Python and JavaScript code; findings appear under the repository's Security tab.
- **Trivy** checks the Python packages the app runs on, and the Docker image: on a pull request, and before it is published.
- **npm audit** checks the libraries the templates load from CDNs (`.github/scripts/audit_cdn_libraries.py`), which Dependabot and Trivy don't see.
- **zizmor** checks the workflows themselves.
- **gitleaks** checks the whole git history for committed secrets, such as keys and tokens. It uses its own rules, so a `.gitleaks.toml`, a `.gitleaksignore` or a `gitleaks:allow` comment can't hide a finding. The log says where a secret is, never the secret itself. A finding known not to be a secret, such as minified code that looks like a key, is listed by its fingerprint in the step of `security.yml`, with the reason; a fingerprint names one line of one commit, so it lets nothing new through. A secret found there has to be revoked: removing it from the history doesn't make it secret again.

A library loaded from a CDN must have a fixed version and an `integrity` hash; a test fails otherwise.

## 📚 Documentation

If your PR adds a feature or changes behavior:

- Update the docs in `docs-site/docs` that describe it, following the [docs style guide](style-guide.md)
- Add a brief note under Unreleased in the [changelog](changelog.md) (I'll handle version numbering)

## ❓ Questions?

Not sure about something? Open a [discussion](https://github.com/mark-me/mixtape-society/discussions) or comment on a relevant issue. I'll respond when I can.

## ⚖️ License

By contributing, you agree your contributions will be licensed under the [MIT License](https://opensource.org/licenses/MIT).

---

Thanks for considering contributing to Mixtape Society. Even small fixes are appreciated. 🎧
