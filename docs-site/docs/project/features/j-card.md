---
icon: lucide/printer
---

# A J-card to Print

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v1.2.0](../roadmap.md#v120) | Planned | [#469](https://github.com/mark-me/mixtape-society/issues/469) | [Side A and side B](tape-sides.md), [Sharing Mixtapes](../../user/creators/sharing.md) |

## Why

A link is hard to wrap. A J-card is the folded paper inlay of a cassette case: put one in an empty case, and there is something to give, with the mixtape behind its QR code.

## What you see

A button **J-card** in the **Share Mixtape** dialog. It asks for two names, **From** and **To**, and whether to print the liner notes. Then it downloads a PDF of one page, with lines that show where to cut and fold.

The card has these parts:

| Part | What is on it |
| ---- | ------------- |
| Front | The cover and the title |
| Spine | The title |
| Back flap | From and To |
| Inside | The tracks, under **Side A** and **Side B** when the mixtape has sides, and the QR code |
| Extra panel | The liner notes, if you chose them |

## Rules

- **The size of a real cassette case**, when printed at 100%. The page says so next to the card, with a line of 5 cm to measure.
- **Printed on one side** of an A4 or Letter sheet; you choose which.
- **The names are optional**, and only on the card: they aren't saved with the mixtape. The QR code opens the share link, not a gift page.
- **What doesn't fit is made smaller, then cut off.** Track names end in "…". When the track list or the liner notes are cut off, the dialog says so before you print.
- **Liner notes as plain text**, with the track references filled in; links and pictures are left out.
- **The QR code must scan.** It is at least 2.5 cm wide, and a test reads it from the PDF.
- **For the owner.** Listeners don't get the button. For a mixtape that isn't shared, the dialog says that the code won't work until you share it.
- **Made on your own server**, without an outside service.

## Not included

- The length of the tracks and sides.
- Other cards: a CD sleeve, a postcard, stickers. They stay on the [ideas](../ideas/ideas.md) page.
- Choosing fonts, colors or a layout.

## Open questions

- Which characters the fonts in the image can print. Titles in Japanese or Cyrillic must not become empty boxes.

## Done when

- [ ] The dialog makes the PDF, with and without names, liner notes and sides
- [ ] A printed card fits a cassette case, and a phone scans its code
- [ ] Long titles, many tracks and long notes stay inside the card
- [ ] The guide explains printing and folding, and tests check the PDF
