---
icon: lucide/flip-horizontal-2
---

# Side A and Side B

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v1.2.0](../roadmap.md#v120) | In review | [#467](https://github.com/mark-me/mixtape-society/issues/467) | [Tape length](tape-length.md), [A J-card](j-card.md), [D9](../decisions.md#d9) |

## Why

A cassette has two sides, and a maker uses them: side A ends on a strong song, side B opens with another mood. In the cassette view, side B is now the second half of the tracks, wherever that falls. The maker has no say in it.

## What you see

- **In the editor**, you can split the mixtape into two sides. A line **Side B** then stands between two tracks in the list. Drag it, or drag tracks across it, to choose where side B starts.
- **In the player**, the track list has the headings **Side A** and **Side B**. The music plays on from one side to the next.
- **In the cassette view**, the music stops after the last track of side A. **Turn the tape over** turns the cassette and starts side B. With **AUTO-REVERSE** on, the tape turns by itself and the music plays on.

## Rules

- **Optional.** A mixtape without sides looks and plays as it does now, also in the cassette view: there it changes to side B halfway and plays on.
- **Both sides have a track.** The line can't be put before the first track or after the last. If a change leaves a side empty, the mixtape has no sides until you split it again.
- **AUTO-REVERSE is the listener's choice.** It is off at first, and the browser remembers it.
- **Only at the end of side A.** Choosing a track on side B, or pressing next on the last track of side A, turns the tape at once.
- **No stop where the listener can't turn the tape**: while casting, and while shuffle is on, the music plays on.
- **Repeat goes through both sides.** After side B it starts at side A again.
- **Part of the mixtape.** The place where side B starts is kept in the mixtape's file, so a backup and a copy have it, and mixtapes made before keep working.

## Not included

- More than two sides, or more than one tape.
- A cover, title or liner notes for each side.
- A stop between the sides outside the cassette view.

## Done when

- [x] The editor splits a mixtape into two sides, and keeps the split when tracks move
- [x] The player shows the sides, also offline
- [x] The cassette view stops after side A, and plays on with AUTO-REVERSE on
- [x] A mixtape without sides looks and plays as before
- [x] The guides for the owner and the listener explain it, and tests check it
