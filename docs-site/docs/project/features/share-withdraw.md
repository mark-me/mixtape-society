---
icon: lucide/link-2-off
---

# Take a Link Back

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v1.0.0](../changelog.md#v100) | Released: [#286](https://github.com/mark-me/mixtape-society/pull/286) | [#378](https://github.com/mark-me/mixtape-society/issues/378) | [Sharing Mixtapes](../../user/creators/sharing.md#withdraw), [D6](../decisions.md#d6) |

## Why

Sharing is what the app is for, but a link once given away couldn't be taken back. A link passed on further than meant, or a mixtape made for one evening, stayed playable for anyone who had it, unless the owner deleted the mixtape.

## What you see

- **The Share tab** of the share dialog tells the owner whether the mixtape is shared, and until when.
- **Stop sharing** ends the link at once.
- **For 1 day**, **For 1 week**, **For 1 month** or **Without an end**, then **Change** (or **Share again**), sets how long the link works from now.
- **My Mixtapes** marks a mixtape **Not shared**, or **Shared until** a date.
- **The player** tells the owner when the mixtape they play is not shared.
- **A listener** with the link of a mixtape that isn't shared gets a page that says so.

## Rules

- **Shared until the owner chooses otherwise.** A mixtape without the field `sharing`, such as every mixtape made before this feature, is shared without an end, so links given away keep working.
- **What stops.** For a visitor without a login, the share page, the gift pages, the embedded player, the playlist, the QR codes and the tracks of the mixtape stop. The page says the mixtape is no longer shared, without its title or tracks, with status `410`. A track that is also in another mixtape that is shared still streams ([D7](../decisions.md#d7)).
- **The owner keeps it.** The owner can still open and play a mixtape that isn't shared.
- **The same link comes back.** Sharing again brings the same link back to life, for everyone who had it ([D6](../decisions.md#d6)).
- **Offline copies.** A listener's device drops the kept page when it next opens the link online.

## Not included

- A link per listener, or a new link for a mixtape that was withdrawn ([D6](../decisions.md#d6)).
- A password on a mixtape.
- Counting who opened a link ([D3](../decisions.md#d3)).

## Open questions

- None left.

## Done when

- [x] The owner can stop sharing a mixtape, or share it for a day, a week, a month or without an end
- [x] A mixtape that isn't shared gives a visitor without a login a page that says so, and its gift pages, playlist, QR codes and tracks stop
- [x] Mixtapes made before keep working without a change
- [x] The guide explains it: [Stop sharing, or share for a while](../../user/creators/sharing.md#withdraw)
