# Working in this repository

Mixtape Society is a self-hosted Flask app for sharing mixtapes from your own music library. Mark owns it and decides; you work in it as an assistant.

Follows the playbook, version 1: https://github.com/mark-me/.github/blob/main/PLAYBOOK.md. Read it before you change anything: it holds the docs, the roadmap and functional design, the known issues and decisions, the issues and the [project board](https://github.com/users/mark-me/projects/3), and how to work here. What follows is particular to this repository, or says it more precisely.

## Before you change anything

- Read [docs-site/docs/project/decisions.md](docs-site/docs/project/decisions.md). If a request clashes with a decision, say which one before building, and let Mark decide whether the decision changes. Don't work around a decision quietly.
- Check claims in the docs against the app. Don't write that the app does something unless the code or a test shows it.

## Git

- One feature or fix per branch, made from `master`.
- Commit, push or open a pull request only when Mark asks. Never merge, never force-push.
- Write each paragraph of a commit message on one line.
- No `Co-Authored-By` trailer in commits, and no "Generated with Claude Code" line in pull requests.
- Pull request descriptions in English, following [.github/pull_request_template.md](.github/pull_request_template.md).

## Language

- Code, docs, UI text and pull requests in English.
- Reply to Mark in Dutch.

## Tests

- Unit tests: `uv run python -m pytest`
- Browser tests: `uv run --group browser python -m pytest tests/browser`
- After a change to the player or to the browser tests, also run `scripts/browser-tests-like-ci.sh`: CI is slower and has no sound card, which the local run doesn't show.
- A failing test is fixed, not retried until it passes.

## Docs

- Write docs as [docs-site/docs/project/style-guide.md](docs-site/docs/project/style-guide.md) says: for the page's reader, only what the app does, one home per fact, no marketing tone.
- The docs are in `docs-site/docs`, built with Zensical. Check a docs change with a strict build: `uv run python -m zensical build --strict` from `docs-site`, in a copy without `docs-site/.cache`, since the cache hides warnings.
- Add user-facing changes to the changelog (`docs-site/docs/project/changelog.md`) under Unreleased.
