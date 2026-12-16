---
icon: lucide/badge-check
---

# What Stays Stable

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v1.0.0](../roadmap.md#v100) | In progress | [#381](https://github.com/mark-me/mixtape-society/issues/381) | [Changelog](../changelog.md), [Installation](../../user/creators/installation.md#update) |

## Why

Until 1.0, anything may still change between versions. A mixtape is a gift: its link is in someone's messages and its QR code is printed on a card, for years. An update must not break those, a backup must still open, and an install must keep running with the same settings.

## What you see

- **A page for developers and self-hosters** that lists what stays stable, and what a major version may change.
- **Update notes** in the changelog for every release that changes something on that list, with what to do.

## Rules

From 1.0 on, these change only in a new major version, and then with a way over:

- **The addresses listeners get**: the share link `/play/share/<slug>`, the gift links `/play/gift-playful/<slug>` and `/play/gift-elegant/<slug>` with their `to`, `from` and `note`, the embedded player `/play/embed/<slug>`, and the playlist `/play/share/<slug>/playlist.m3u8`. A mixtape's slug, once made, stays ([D6](../decisions.md#d6)).
- **The mixtape files**: `<slug>.json` in `mixtapes/`, and their covers. A change to how a mixtape is stored comes with a migration, and the [upgrade test](../contributing.md#-testing) opens the data of every release from v0.11.0 on.
- **The backup**: a `.zip` made by any release from v0.11.0 on can be restored.
- **The settings**: the environment variables `PASSWORD`, `APP_ENV`, `MUSIC_ROOT`, `DATA_ROOT`, `LOG_LEVEL`, `SESSION_COOKIE_SECURE` and `TRUSTED_PROXIES`. New optional ones may come in any version.
- **The data folder**: where the mixtapes, their covers and the gift preferences are in `DATA_ROOT`.

Not on the list, free to change in any version: the look of the pages, the owner's addresses (the editor, My Mixtapes), the routes the pages call themselves, the log, the library database and the caches, which the app makes again from the music.

## Not included

- A promise about the Python code as a library: Mixtape Society is an application.

## Open questions

- Whether the app makes the library database again by itself when its layout changes, or an update note asks for **Reset Database**.
- Whether the QR code addresses (`/qr/...`) belong on the list. A printed code holds the share or gift link, not the QR address, so it doesn't need them.

## Done when

- [x] A test upgrades the data of every release from v0.11.0 on and checks that every mixtape still opens and plays ([#373](https://github.com/mark-me/mixtape-society/pull/373))
- [x] The guides are checked against the app: everything they describe works as described ([#377](https://github.com/mark-me/mixtape-society/pull/377))
- [ ] The page lists what stays stable and is linked from the installation guide
