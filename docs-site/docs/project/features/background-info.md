---
icon: lucide/book-open-text
---

# Background in the Liner Notes

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v1.1.0](../roadmap.md#v110) | Planned | [#444](https://github.com/mark-me/mixtape-society/issues/444) | [Liner notes](../../user/creators/editor.md#liner-notes), [D2](../decisions.md#d2), [D3](../decisions.md#d3) |

## Why

The sleeve of a record tells who plays on it and where it was made. In the liner notes the maker has to look that up and type it over.

## What you see

While writing liner notes, the owner picks an artist, album or track of the mixtape and gets some background on it, to put in the notes and edit.

## Rules

- **The owner asks for it.** Nothing is looked up or added by itself.
- **It becomes text of the notes.** Once in, it is the owner's to change or delete, and the listener's page needs no outside service for it.
- **Nothing about listeners goes out** ([D3](../decisions.md#d3)): only the owner's editor looks things up.
- **The source is named** in the notes, where its license asks for that.
- **Without internet, or when nothing is found**, the editor says so, and the notes work as before.

## Not included

- Lyrics.
- Pictures, players or other content that loads from an outside service on the listener's page ([D2](../decisions.md#d2)).

## Open questions

- **Where it comes from.** The tags in the music files need no internet but hold little: year, genre, album artist. MusicBrainz has facts, such as release dates and labels. Wikipedia has text, under a license that asks for attribution.
- An outside source learns which artists the owner looks up, and the app now sends nothing out by itself. Whether that is acceptable, and whether it is off until the owner turns it on in the settings.
- How to pick the right one when several artists share a name.
- The language of the text.

## Done when

- [ ] The owner can put background on an artist, album or track of the mixtape in the liner notes
- [ ] The listener's page loads nothing from the source
- [ ] It fails without harm when the source can't be reached or finds nothing
- [ ] The guide explains it and says what is sent to whom, and a test checks it
