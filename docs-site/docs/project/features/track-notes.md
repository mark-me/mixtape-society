---
icon: lucide/message-square-quote
---

# A Note per Track

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v1.1.0](../changelog.md#v110) | Released: [#450](https://github.com/mark-me/mixtape-society/pull/450) | [#443](https://github.com/mark-me/mixtape-society/issues/443) | [Liner notes](../../user/creators/editor.md#liner-notes) |

## Why

A mixtape is chosen track by track, and the reason for a track is often what the maker wants to tell. The liner notes are one text for the whole mixtape: a listener who plays track 7 has to look up what they say about it, and usually doesn't.

## What you see

- **In the editor**, each track in the list has a line **Add a note** under its title, which opens a text field. Once written, the line shows the note.
- **In the player**, the note of the track that plays shows with its title, and goes when the next track starts.
- **In the cassette view**, it is a strip of paper below the tape. On a phone on its side, where the tape fills the screen, it lies over the foot of the tape's window.

## Rules

- **Optional.** A track without a note looks as it does now.
- **It belongs to the track in this mixtape.** The same song in another mixtape has its own note or none. Moving a track takes its note along; removing the track removes it.
- **Part of the mixtape.** It is kept in the mixtape's file, so a backup has it, and mixtapes made before keep working.
- **Short, plain text.** At most 280 characters, on one line: a line break becomes a space. What the maker types can't put HTML or scripts in the player.
- **A surprise until it plays.** The track list doesn't show which tracks have a note.
- **Offline too.** A downloaded mixtape shows its notes without internet.

## Not included

- Notes at a moment within a track.
- Notes written by listeners ([D3](../decisions.md#d3)).
- Notes in the [embedded player](../../user/creators/sharing.md#embed): its frame is small, and it links to the full player.
- Notes on the screen of a Chromecast. The page they cast from does show them.

## Done when

- [x] The editor takes a note for each track, and keeps it with the track when it moves
- [x] The player shows the note of the track that plays, also offline
- [x] A mixtape without notes looks and works as before
- [x] The guide explains it, and tests check saving, showing and escaping
