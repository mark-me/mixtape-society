---
icon: lucide/share-2
---

# Add logo to cover for Open Graph

![versioning](../../images/opengraph.png){ align=right width="90" }

The picture a chat app or social site shows when someone shares a mixtape's link: the `og` blueprint in `src/routes/logo_on_cover.py`, registered at `/og`. The player page (`play_mixtape.html`) names it in its [Open Graph](https://ogp.me/) tags.

## 🖼️ `GET /og/cover/<file>` {#route}

Takes a mixtape's own cover from `COVER_DIR` (only the file name counts, so it can't lead out of that folder; a name no file can have is not found) and returns a PNG of 1200 × 630 pixels: the cover scaled to fill that and cropped in the middle, with `static/images/logo.svg` on top, on a black backdrop at 60 % opacity. It needs no login.

| Parameter | Default | What it does |
| --------- | ------- | ------------ |
| `scale` | `0.4` | The logo's longest side, as a share of the picture's short side; above 0 and at most 1 |
| `corner` | `center` | `center`, `top_left`, `top_right`, `bottom_left` or `bottom_right` |
| `margin` | `10` | Pixels from the edge, for a corner; from 0 to 300 |

The cover of a mixtape that isn't shared gets `410` without a login, as the mixtape's other files do (see [Sharing](../mixtape-system/sharing.md#routes)). A missing cover gets `404`, a parameter out of range `400`, before anything is drawn: the logo is drawn at its full size, so without the limit on `scale` a request could make the server draw an image of any size. The player page asks for `scale=0.20`, `corner=center`, `margin=20`. A mixtape without a cover of its own names `static/images/default_cover.jpg` instead, without a logo. Both are full addresses, and the page's Twitter card names the same picture.

The picture is made again on every request; nothing is cached.

## 🧪 Tests {#tests}

- `tests/test_og_cover.py`: the picture the player page asks for, a missing cover, and every parameter out of range refused before the logo is drawn.
- `tests/test_templates.py`: the player page's preview tags name full addresses, each once.
- `tests/test_images.py`: the picture fits the 1200 × 630 card, and the logo is drawn from the SVG.

## 🔌 API {#api}

### ::: src.routes.logo_on_cover
