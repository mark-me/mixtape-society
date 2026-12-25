---
icon: lucide/link
---

# A Link to One Track

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v1.2.0](../roadmap.md#v120) | In review | [#470](https://github.com/mark-me/mixtape-society/issues/470) | [D6](../decisions.md#d6), [What stays stable](../../developer/stability.md) |

## Why

"Listen to the third one" means the other person has to open the mixtape and count. A link can open the mixtape at that track.

## What you see

- **In the player**, each track has a button **Copy link to this track**. It copies the share link with the number of the track after it, such as `/play/share/summer-vibes#track=3`.
- **Whoever opens the link** sees the whole mixtape, scrolled to that track, which is marked. The play button starts there, and the mixtape plays on from it.

## Rules

- **The same link, with a place in it.** It isn't a second link to the mixtape ([D6](../decisions.md#d6)): when you stop sharing the mixtape, the links to its tracks stop too.
- **It names a place, not a song.** `#track=3` is the third track. If the maker changes the order, the link opens what is third then.
- **Nothing plays by itself.** The listener presses play.
- **It goes before where the listener left off** in that mixtape. Once they press play, the page's address no longer names the track, so opening the page again goes on where they were.
- **Another track link opened in the same tab** stops the music and goes to that track. While casting, it does nothing.
- **A number the mixtape doesn't have** opens the mixtape as the plain link does.
- **It stays stable.** Links given away keep working, so the form goes on the list of [what stays stable](../../developer/stability.md).

## Not included

- A link to a moment within a track.
- A link that gives only one track, without the rest of the mixtape.
- A link to a track from a gift page or in the embedded player.
- A picture of the track in link previews: a chat app shows the mixtape, as the server never sees the part after `#`.

## Done when

- [x] The player copies a link to a track, and opens such a link at that track, also offline
- [x] A wrong number opens the mixtape as usual
- [x] The form is on the list of what stays stable
- [x] The guide for listeners explains it, and tests check it
