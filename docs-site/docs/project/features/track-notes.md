---
icon: lucide/message-square-quote
---

# A Note per Track

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v1.1.0](../roadmap.md#v110) | Planned | [#443](https://github.com/mark-me/mixtape-society/issues/443) | [Liner notes](../../user/creators/editor.md#liner-notes) |

## Why

A mixtape is chosen track by track, and the reason for a track is often what the maker wants to tell. The liner notes are one text for the whole mixtape: a listener who plays track 7 has to look up what they say about it, and usually doesn't.

## What you see

- **In the editor**, each track in the list has a place to write a short note.
- **In the player**, the note of the track that plays shows with its title, and goes when the next track starts.

## Rules

- **Optional.** A track without a note looks as it does now.
- **It belongs to the track in this mixtape.** The same song in another mixtape has its own note or none. Moving a track takes its note along; removing the track removes it.
- **Part of the mixtape.** It is kept in the mixtape's file, so a backup has it, and mixtapes made before keep working.
- **Shown as text.** What the maker types can't put HTML or scripts in the player.
- **Offline too.** A downloaded mixtape shows its notes without internet.

## Not included

- Notes at a moment within a track.
- Notes written by listeners ([D3](../decisions.md#d3)).

## Open questions

- Plain text only, or Markdown as in the liner notes.
- How long a note may be.
- Where it shows in the cassette view, the embedded player and on a Chromecast, or whether it is left out there.
- Whether the track list shows which tracks have a note before they play. That would give away a surprise.

## Done when

- [ ] The editor takes a note for each track, and keeps it with the track when it moves
- [ ] The player shows the note of the track that plays, also offline
- [ ] A mixtape without notes looks and works as before
- [ ] The guide explains it, and tests check saving, showing and escaping
