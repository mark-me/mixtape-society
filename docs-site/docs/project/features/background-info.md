---
icon: lucide/book-open-text
---

# Background in the Liner Notes

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v1.1.0](../changelog.md#v110) | Released: [#451](https://github.com/mark-me/mixtape-society/pull/451) | [#444](https://github.com/mark-me/mixtape-society/issues/444) | [Liner notes](../../user/creators/editor.md#liner-notes), [D2](../decisions.md#d2), [D3](../decisions.md#d3) |

## Why

The sleeve of a record tells who plays on it and where it was made. In the liner notes the maker has to look that up and type it over.

## What you see

While writing liner notes, the owner clicks the **W** button on the toolbar and picks an artist, album or track of the mixtape. **Look up** shows the Wikipedia articles that may be about it, each with its first paragraph. **Add to notes** puts that paragraph in the notes, with a link to the article, for the owner to edit.

## Rules

- **Off until the owner turns it on**, with the setting `WIKIPEDIA_LANGUAGE`, which also picks the language: `en` or `nl`. Without it the button isn't there.
- **The owner asks for it.** Nothing is looked up or added by itself, also not when the dialog opens.
- **Wikipedia gets names only**: those of the artist, album or track. The app's server asks, not the owner's browser.
- **The owner picks the article**, as several artists can share a name. For an artist, the name of an album goes along to find the right one.
- **It becomes text of the notes.** Once in, it is the owner's to change or delete, and the listener's page needs no outside service for it.
- **Nothing about listeners goes out** ([D3](../decisions.md#d3)): only the owner's editor looks things up.
- **The source is named** in the notes, as Wikipedia's license asks: the article and the license.
- **Without internet, or when nothing is found**, the editor says so, and the notes work as before.

## Not included

- Lyrics.
- Pictures, players or other content that loads from an outside service on the listener's page ([D2](../decisions.md#d2)).

- Other sources, such as MusicBrainz, and more than one language at a time.

## Done when

- [x] The owner can put background on an artist, album or track of the mixtape in the liner notes
- [x] The listener's page loads nothing from the source
- [x] It fails without harm when the source can't be reached or finds nothing
- [x] The guide explains it and says what is sent to whom, and a test checks it
