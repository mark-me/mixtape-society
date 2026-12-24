---
icon: lucide/copy
---

# Copy a Mixtape

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v1.1.0](../changelog.md#v110) | Released: [#453](https://github.com/mark-me/mixtape-society/pull/453) | [#445](https://github.com/mark-me/mixtape-society/issues/445) | [D6](../decisions.md#d6), [Sharing Mixtapes](../../user/creators/sharing.md) |

## Why

Without a copy, a variant of a mixtape, with a few other tracks for someone else, has to be made again from nothing. And a mixtape has one link: stopping it for one group stops it for everyone.

## What you see

A **Copy** button for a mixtape on **My Mixtapes**. It asks for the title of the copy, makes a new mixtape with the same tracks, notes on them, cover and liner notes, and opens it in the editor.

## Rules

- **A mixtape of its own.** Changing, sharing or deleting the copy leaves the original as it is, and the other way around. The copy has its own cover file.
- **A link of its own**, made from its title as for every mixtape ([D6](../decisions.md#d6)). As that link stays, the title is asked before the copy is made, with "Summer Vibes (copy)" as the suggestion.
- **Not shared yet.** The owner shares the copy when it is ready.
- **The original's link stays** as it is, and so does whether it is shared.

## Not included

- A copy that follows changes to the original.
- Copying by listeners.

## Done when

- [x] Copy on My Mixtapes makes a mixtape with the same tracks, cover and liner notes
- [x] The copy and the original can each be changed, shared and deleted without touching the other
- [x] D6 says how a copy fits
- [x] The guide explains it, and tests check it
