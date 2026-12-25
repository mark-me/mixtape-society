---
icon: lucide/printer
---

![J-card](../../images/recorder.png){ align=right width="90" }

# J-card

The package `src/j_card` draws the paper inlay of a cassette case as a PDF of one page. What is on the card and how the owner prints it is in the [user guide](../../user/creators/sharing.md#j-card).

| File | What it does |
| ---- | ------------ |
| `card.py` | `draw_j_card(card)` places everything on the sheet and gives the PDF as bytes; `Card` holds what goes on it |
| `lettering.py` | `Lettering` measures, cuts off, wraps and draws text, in one weight |
| `plain_notes.py` | `plain_notes()` takes the Markdown out of the liner notes and fills in track references |

## 🗺️ The route {#route}

`POST /j-card/<slug>`, in `src/routes/j_card_blueprint.py`, is for the owner only. It takes JSON, and every field is optional:

| Field | |
| ----- | - |
| `to`, `from` | The names, of which the first 100 characters count |
| `notes` | `true` to print the liner notes |
| `paper` | `a4` or `letter`; anything else is `a4` |

It is a POST so that the names stay out of the addresses that servers write in their logs. The answer is the PDF, with `Cache-Control: no-store`. The header `X-J-Card-Notices` names what the owner should know before printing, separated by spaces:

| Notice | Meaning |
| ------ | ------- |
| `tracks` | Not every track fits |
| `notes` | The liner notes are cut off |
| `characters` | Some characters can't be printed and are left out |

An unknown mixtape gives 404, and a card that can't be drawn 500. `static/js/common/jCard.js` sends the request from the **J-card** tab, saves the PDF, and shows the notices.

## 📐 The layout {#layout}

All sizes in `card.py` are in millimetres. The card is 101.6 high. Its panels, from left to right on the sheet, are the back flap (27), the spine (12.7), the front (65), the inside (63.5) and, with liner notes, the notes (62.5). The last two fold behind the front, so each is a little narrower than the one before.

Text gets the largest size at which it fits, down to 5.5 points for the tracks and the notes. A track list too long for one column at that size gets two, one for each side if the mixtape has sides. What still doesn't fit is left out, with a notice.

The QR code is 27 mm wide, black and without a logo. It is drawn as shapes, so it prints sharp.

## 🔤 Fonts {#fonts}

Cairo doesn't look for a second font when the first lacks a character, and prints an empty box. `Lettering` therefore looks up each character in the fonts of `FONTS`, in that order, and leaves out what none of them has. A font that isn't installed is passed over.

The image has DejaVu Sans, for Latin, Greek and Cyrillic, and WenQuanYi Micro Hei, for Chinese, Japanese and Korean (`fonts-dejavu-core` and `fonts-wqy-microhei` in `docker/Dockerfile`). When you run the app without Docker, it uses what your system has of these; Noto Sans CJK works too.

Hebrew and Arabic are left out as well, although DejaVu has them: they run from right to left, and Cairo alone would print them backwards.

## 🧪 Tests {#tests}

- `tests/test_j_card.py` reads the PDF back: the text, the page size, that nothing lies outside the card, and the QR code, scanned from a picture of the page.
- `tests/browser/test_j_card.py`: the tab in the share dialog, the download and the notices.

## 🔌 API

### ::: src.j_card.card

### ::: src.j_card.lettering

### ::: src.j_card.plain_notes
