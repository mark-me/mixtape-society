---
icon: lucide/code
---

# A Mixtape on Another Website

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v1.0.0](../changelog.md#v100) | Released: [#371](https://github.com/mark-me/mixtape-society/pull/371) | [#380](https://github.com/mark-me/mixtape-society/issues/380) | [Sharing Mixtapes](../../user/creators/sharing.md#embed) |

## Why

A mixtape made for a blog post or a personal website could only be linked to: the reader had to leave the page to hear it.

## What you see

- **The Embed tab** in the share dialog shows the code for the page, **Copy Code**, and a preview of the player.
- **On the other website**, a small player plays the mixtape: the cover, the title, the tracklist, play and pause, the previous and next track, and a link that opens the full player.

## Rules

- **Its own address.** The player is at `/play/embed/<slug>`, and the code is an `<iframe>` with that address.
- **Any website may show it.** The page allows framing by any site; the app's other pages don't.
- **While it is shared.** When the mixtape is [not shared](share-withdraw.md), the player says that the mixtape is no longer shared, with status `410`, also to the owner: a browser doesn't send the owner's login to a page in another site's frame.
- **Small.** The page loads no libraries from a CDN and no service worker, and plays at Medium quality.
- **Nothing about the reader.** The app tells the other website nothing about who plays the mixtape ([D3](../decisions.md#d3)).

## Not included

- The full player's settings in the frame: quality, shuffle, repeat, crossfade, the sleep timer and cassette mode.
- Offline listening in the frame.

## Open questions

- None left.

## Done when

- [x] The Embed tab gives the code, a button to copy it and a preview
- [x] Another website can show the player, and it plays there
- [x] The player says the mixtape is no longer shared when it isn't
- [x] The guide explains it: [Put it on a website](../../user/creators/sharing.md#embed)
