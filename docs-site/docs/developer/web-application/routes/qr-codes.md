---
icon: lucide/qr-code
---

![QR Codes](../../../images/qr-code.png){ align=right width="90" }

# QR Codes

The QR blueprint (`src/routes/qr_blueprint.py`) makes the QR codes of the share dialog. A code opens a mixtape's share link or one of its gift links. The images themselves are drawn by `src/qr_generator/qr_generator.py`.

## 🗺️ The routes

| Route | Gives | Used by |
| ----- | ----- | ------- |
| `GET /qr/<slug>.png` | The QR code alone, with the site logo in the middle | The code shown in the share dialog |
| `GET /qr/<slug>/download` | The cover, a banner with the title, and the QR code below them, as a download | **Download QR** in the share dialog |

Both are open to anyone, with one exception: for a mixtape that isn't shared, a visitor without a login gets `410 Gone`. The owner gets the codes of every mixtape. Why, and the `no-store` header on the 410, are on [Sharing](../../mixtape-system/sharing.md#routes).

```mermaid
sequenceDiagram
    participant UI as Share dialog
    participant Flask as QR blueprint
    participant MM as MixtapeManager
    participant QRGen as qr_generator

    UI->>Flask: GET /qr/summer-vibes.png?size=400&type=share
    Flask->>MM: get('summer-vibes')
    alt no such mixtape
        Flask-->>UI: 404
    else not shared, and no login
        Flask-->>UI: 410, Cache-Control: no-store
    else
        Flask->>Flask: Link for the type, logo (and cover)
        Flask->>QRGen: generate_mixtape_qr(...)
        QRGen-->>Flask: PNG bytes
        Flask-->>UI: 200 PNG
    end
```

The download route goes the same way, and calls `generate_mixtape_qr_with_cover` with the cover from `COVER_DIR` and the title.

## 🕵🏻‍♂️ Query parameters

All are optional.

| Parameter | Route | Default | Values |
| --------- | ----- | ------- | ------ |
| `size` | both | 400 (`.png`), 800 (download) | Width of the code in pixels: 1–800 (`.png`), 1–1200 (download). A value that is no whole number gives the default; one outside the range is kept within it. |
| `type` | both | `share` | `share` for the share link, `gift-playful` or `gift-elegant` for that gift link |
| `to`, `from`, `note` | both | — | For a gift type: added to the gift link, as the gift page reads them, so the code opens the gift as the owner made it |
| `logo` | `.png` | `true` | `false` leaves the logo out |
| `include_cover` | download | `true` | `false` leaves the cover out |
| `include_title` | download | `true` | `false` leaves the title banner out |

The share dialog (`static/js/common/qrShare.js`) asks for `size=400&logo=true` for the code it shows, and `size=800&include_cover=true&include_title=true` for **Download QR**, each with the `type` of the tab that is open and, for a gift, the names and the note.

## 🗨️ Responses

| Status | When | Headers |
| ------ | ---- | ------- |
| **200** | The PNG | `.png`: `Cache-Control: private, max-age=3600` and `Content-Disposition: inline; filename="<slug>-qr.png"` (`<slug>-gift.png` for a gift).<br>Download: `Content-Disposition: attachment; filename="<title>-mixtape-qr-code.png"` (`-gift-qr-code.png` for a gift), with every character of the title other than letters, digits, space, `-` and `_` turned into `_`. |
| **404** | No mixtape with this slug | — |
| **410** | The mixtape isn't shared, and the request has no login | `Cache-Control: no-store` |
| **500** | Drawing the code failed; the message says so, or that the `qrcode` library is missing | — |

The 404 and 500 are Flask's error pages (`abort`), not JSON.

`Cache-Control` on the `.png` is `private`: the owner gets codes a listener may not, so no shared cache may keep them.

## 🖼️ Logo and cover

- The logo is `static/images/logo-qr.png`, a PNG because Pillow, which draws it, can't open an SVG. The rings in its reels are grey, not white as in `logo.png`: white rings look like the corner marks of a QR code, and some scanners then don't read the code. Without the file, the code has no logo.
- The cover is the mixtape's own cover file in `COVER_DIR` (`DATA_ROOT/mixtapes/covers`). A mixtape without a cover, or with a missing file, gets a download without the cover.

## 🔌 API

### ::: src.routes.qr_blueprint
