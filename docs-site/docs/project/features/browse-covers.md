---
icon: lucide/image-down
---

# Smaller Covers on My Mixtapes

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v1.1.0](../roadmap.md#v110) | Planned | [#382](https://github.com/mark-me/mixtape-society/issues/382) | [Cover art](../../development/media-assets/cover-art/index.md) |

## Why

**My Mixtapes** shows each mixtape's cover as a tile of 120 by 120 pixels, but loads the cover itself, which can be 1200 pixels wide. With many mixtapes the page loads slowly, most of all on a phone away from home. Album covers already come in smaller sizes, made from the cached cover when first asked for.

## What you see

The same page, which loads faster. Nothing else changes.

## Rules

- **Made when first needed.** A smaller cover is made from the mixtape's cover the first time the page asks for it, and kept.
- **Sharp on sharp screens.** A size for the tile, and one twice as large for screens with more pixels.
- **A changed cover shows.** When the owner gives a mixtape another cover, the smaller ones are made again; the page never shows the old one.
- **Gone with the mixtape.** Deleting a mixtape removes its smaller covers.
- **When one can't be made**, the page shows the cover itself, as now.

## Not included

- Smaller covers in the player, the gift pages or the QR code: they show the cover large.

## Open questions

- Whether the tile crops a cover that isn't square, as it does now, or the smaller cover is made square.

## Done when

- [ ] My Mixtapes loads small covers, in two sizes
- [ ] A changed cover shows at once, and a deleted mixtape leaves no small covers behind
- [ ] A test checks the sizes and that a changed cover is made again
