---
icon: lucide/ruler
---

# Tape Length

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v1.2.0](../roadmap.md#v120) | In review | [#468](https://github.com/mark-me/mixtape-society/issues/468) | [Side A and side B](tape-sides.md), [Make a mixtape](../../user/creators/editor.md) |

## Why

A mixtape can go on forever, and a long one is less often played to the end. On a cassette the tape ran out, so the maker had to choose. The editor doesn't show how long a mixtape is either.

## What you see

- **The total time** of the mixtape, above its tracks in the editor.
- **A choice of tape**: **No limit**, **C60** (30 minutes a side) or **C90** (45 minutes a side).
- **With a tape chosen**, the minutes left on each side. When a side is too long, the editor says by how much, and marks the tracks that don't fit.

## Rules

- **It starts at No limit**, for a new mixtape and for those made before.
- **A warning, not a lock.** You can add tracks, move them and save, also when a side is too long.
- **A tape has two sides.** Choosing one splits a mixtape that has no sides yet: side B starts at the first track that doesn't fit on side A. If everything fits, the split comes when you add a track that doesn't. After that, the line is yours to move. While a tape is chosen the sides can't be taken away; going back to **No limit** keeps them, and then they can.
- **A track is on one side.** It isn't cut off or spread over both.
- **A track without a known length** doesn't count. The editor says how many there are, so the time is not taken for exact.
- **For the maker only.** Listeners don't see the tape length or the warning.
- **Part of the mixtape.** The choice is kept in the mixtape's file, so a backup and a copy have it.

## Not included

- Other lengths, or a length of your own.
- Choosing tracks for you to fill a side.
- Counting a listener's [crossfade](../decisions.md#d9), which makes the mixtape a little shorter.

## Done when

- [x] The editor shows the total time, and with a tape chosen the time left on each side
- [x] It marks the tracks that don't fit, and still saves the mixtape
- [x] A mixtape without a tape length works as before
- [x] The guide explains it, and tests check it
