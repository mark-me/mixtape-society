# Working in this repository

Mixtape Society is a self-hosted Flask app for sharing mixtapes from your own music library. Mark owns it and decides; you work in it as an assistant.

Follows the playbook, version 2.3 ([PLAYBOOK.md](https://github.com/mark-me/.github/blob/main/PLAYBOOK.md)). Read it before you change anything: it holds the docs, the roadmap and functional design, the known issues and decisions, the issues and the project board, and how to work here (branches, commits, pull requests, language, tests). What follows is particular to this repository.

## The repository

- Main branch: `master`. Project board: [Mixtape Society](https://github.com/users/mark-me/projects/3).
- Branches that stay: `master`, `test` (its push builds the `test` image) and `gh-pages` (the source set for GitHub Pages). Others go once merged, as the playbook says.
- Decisions: [docs-site/docs/project/decisions.md](docs-site/docs/project/decisions.md).
- Its own issue forms and pull request template are in [.github/](.github), in place of the shared ones.

## Tests

- Unit tests: `uv run python -m pytest`
- Browser tests: `uv run --group browser python -m pytest tests/browser`
- After a change to the player or to the browser tests, also run `scripts/browser-tests-like-ci.sh`: CI is slower and has no sound card, which the local run doesn't show.

## Docs

- Write docs as [docs-site/docs/project/style-guide.md](docs-site/docs/project/style-guide.md) says, on top of the playbook: for the page's reader, no marketing tone.
- Check a docs change with `uv run python -m zensical build --strict` from `docs-site`, in a copy without `docs-site/.cache`.
