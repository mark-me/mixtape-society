---
icon: lucide/image-down
---

# Smaller Covers on My Mixtapes

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v1.1.0](../changelog.md#v110) | Released: [#441](https://github.com/mark-me/mixtape-society/pull/441) | [#382](https://github.com/mark-me/mixtape-society/issues/382) | [Cover art](../../developer/media-assets/cover-art/index.md) |

## Why

**My Mixtapes** shows each mixtape's cover as a tile of 120 by 120 pixels, or as wide as the screen on a small phone, but loads the cover itself, which can be 1200 pixels wide. With many mixtapes the page loads slowly, most of all on a phone away from home. Album covers already come in smaller sizes, made from the cached cover when first asked for.

## What you see

The same page, which loads faster. Nothing else changes.

## Rules

- **Made when first needed.** A smaller cover is made from the mixtape's cover the first time the page asks for it, and kept.
- **Sharp on sharp screens.** A size for the tile, one twice as large for screens with more pixels, and a larger one for small phones, where the tile is as wide as the screen. The browser picks the one it needs.
- **Same shape as the cover.** The tile crops a cover that isn't square, as before.
- **A changed cover shows.** When the owner gives a mixtape another cover, the smaller ones are made again; the page never shows the old one.
- **Gone with the mixtape.** Deleting a mixtape removes its smaller covers.
- **When one can't be made**, the page shows the cover itself, as now.

## Not included

- Smaller covers in the player, the gift pages or the QR code: they show the cover large.

## Done when

- [x] My Mixtapes loads small covers, in three sizes
- [x] A changed cover shows at once, and a deleted mixtape leaves no small covers behind
- [x] A test checks the sizes and that a changed cover is made again
