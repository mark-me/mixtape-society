---
icon: lucide/smartphone
---

# The Phone's Share Menu

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v1.0.0](../changelog.md#v100) | Released: [#370](https://github.com/mark-me/mixtape-society/pull/370) | [#379](https://github.com/mark-me/mixtape-society/issues/379) | [Sharing Mixtapes](../../user/creators/sharing.md#quick-share) |

## Why

On a phone, **Copy Link** means copying, switching to a chat app and pasting. A phone has a share menu of its own for that, which sends a link straight to a chat, a message or an email.

## What you see

A **Share…** button in the share dialog, next to **Copy Link** and **Download QR**, on devices whose browser has a share menu, as phones do. It opens that menu with the link of the tab in view: the share link on the Share tab, the gift link on the Gift tab.

## Rules

- **Only where it works.** The button shows only when the browser offers the Web Share API; elsewhere the dialog looks as before.
- **Only the link.** The menu gets the link, without a title or text, so what arrives is the same as a copied link.
- **Copy Link stays**, for every device.
- **Cancelled is fine.** Closing the menu without choosing does nothing, and shows no error.

## Not included

- Sharing the QR code or the cover as an image.
- A share menu of the app's own on devices without one.

## Open questions

- None left.

## Done when

- [x] **Share…** shows where the browser has a share menu, and nowhere else
- [x] It shares the share link, or the gift link from the Gift tab
- [x] The guide explains it: [Share a link or QR code](../../user/creators/sharing.md#quick-share)
