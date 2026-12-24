---
icon: lucide/shuffle
---

# A Random Mixtape

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v1.1.0](../changelog.md#v110) | Released: [#442](https://github.com/mark-me/mixtape-society/pull/442) | [#383](https://github.com/mark-me/mixtape-society/issues/383) | |

## Why

With many mixtapes, the ones made long ago are rarely played again: the list starts with the newest. A button that picks one is like taking a tape off the shelf without looking.

## What you see

A **Random** button on **My Mixtapes** that opens the player of a mixtape picked at random.

## Rules

- **For the owner.** My Mixtapes is the owner's page; the button is there.
- **From the mixtapes that show**: all of them, or the ones the search on My Mixtapes found. Also the ones that are not shared, as the owner can play those.
- **Not the same one twice in a row**, when two or more show. The browser remembers the last pick.
- **Without mixtapes**, the button doesn't show. When the search finds none, it can't be clicked.

## Not included

- A random mixtape for listeners. They can't see a list of mixtapes, and a random pick would show them mixtapes given to someone else.

## Done when

- [x] **Random** on My Mixtapes opens the player of a mixtape picked at random
- [x] It doesn't pick the same one twice in a row, and doesn't show without mixtapes
- [x] The guide mentions it, and a test checks it
