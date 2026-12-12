---
icon: lucide/share-2
---

# Add logo to cover for Open Graph

![versioning](../../images/opengraph.png){ align=right width="90" }

The picture a chat app or social site shows when someone shares a mixtape's link: the `og` blueprint in `src/routes/logo_on_cover.py`, registered at `/og`. The player page (`play_mixtape.html`) names it in its [Open Graph](https://ogp.me/) tags.

## 🖼️ `GET /og/cover/<file>` {#route}

Takes a mixtape's own cover from `COVER_DIR` (only the file name counts, so it can't lead out of that folder) and returns a PNG of 1200 × 630 pixels: the cover scaled to fill that and cropped in the middle, with `static/images/logo.svg` on top, on a black backdrop at 60 % opacity. It needs no login.

| Parameter | Default | What it does |
| --------- | ------- | ------------ |
| `scale` | `0.4` | The logo's longest side, as a share of the picture's short side; must be above 0 |
| `corner` | `center` | `center`, `top_left`, `top_right`, `bottom_left` or `bottom_right` |
| `margin` | `10` | Pixels from the edge, for a corner; must be 0 or more |

A missing cover gets `404`, a parameter out of range `400`. The player page asks for `scale=0.20`, `corner=center`, `margin=20`. A mixtape without a cover of its own names `static/images/default_cover.jpg` instead, without a logo.

The picture is made again on every request; nothing is cached.

## ⚠️ Known gaps {#gaps}

- The page's `og:image` for a mixtape without a cover is a relative address, while link previews expect a full one. The page also has `twitter:card` and `twitter:image` twice, and the second `twitter:image` is the plain cover.

## 🧪 Tests {#tests}

`tests/test_images.py`: the picture fits the 1200 × 630 card, and the logo is drawn from the SVG. The route itself, its parameters and its 404 and 400 answers have no test.

## 🔌 API {#api}

### ::: src.routes.logo_on_cover
