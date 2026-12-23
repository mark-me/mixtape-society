---
icon: lucide/qr-code
---

![QR Codes](../../images/qr-code.png){ align=right width="90" }

# QR Code Generation

## 🎯 What the Package Does

The `qr_generator` package creates **PNG QR‑code** images that encode a mixtape’s public URL.
Two flavours are offered:

| Function | Output | Extra visual elements |
| ---------- | -------- | ---------------------- |
| `generate_mixtape_qr` | Plain QR code (square) | Optional centred logo (PNG; not SVG, which Pillow can't open) |
| `generate_mixtape_qr_with_cover` | Composite image (cover → title banner → QR) | Optional cover art, title banner, centred logo |

Both functions return **raw `bytes`** (PNG data) ready to be sent as a Flask `Response` or saved to disk.

## 🔧 Dependencies

The package needs `qrcode` and `pillow`, both in `pyproject.toml`. The routes that serve the codes, with the logo and cover they pass in and their headers, are on [QR Codes](../web-application/routes/qr-codes.md).

## ⚠️ Error Handling

| Situation | Raised Exception | Message (visible to caller) |
| --------- | --------------- | --------------------------- |
| `qrcode` library missing | `ImportError` (raised at the top of each public function) | `"qrcode library not installed. Install with: uv add qrcode pillow"` |
| Logo or cover path does not exist | Silently ignored — the function falls back to a plain QR or a QR without cover. Errors are printed to stdout (`print`) but not propagated. | — |
| `Pillow` fails to open an image (corrupt file) | Caught inside the helper; continues processing | Prints `"Failed to load cover: …"` or `"Failed to add logo to QR code: …"` and continues with the rest of the image. |
| Invalid `size` / `qr_size` (negative, zero) | Not validated here — `Pillow` raises a `ValueError` during resize | Propagates to the caller. The QR routes keep the size between 1 and their maximum, so they never pass one. |

## 🔌 API

### ::: src.qr_generator.qr_generator
