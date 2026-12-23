---
icon: lucide/copy
---

# Copy a Mixtape

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v1.1.0](../roadmap.md#v110) | Planned | [#445](https://github.com/mark-me/mixtape-society/issues/445) | [D6](../decisions.md#d6), [Sharing Mixtapes](../../user/creators/sharing.md) |

## Why

A variant of a mixtape, with a few other tracks for someone else, now has to be made again from nothing. And a mixtape has one link: stopping it for one group stops it for everyone.

## What you see

A **Copy** action for a mixtape on **My Mixtapes**. It makes a new mixtape with the same tracks, cover and liner notes, and opens it in the editor.

## Rules

- **A mixtape of its own.** Changing, sharing or deleting the copy leaves the original as it is, and the other way around. The copy has its own cover file.
- **A link of its own**, made from its title as for every mixtape ([D6](../decisions.md#d6)).
- **The original's link stays** as it is, and so does whether it is shared.

## Not included

- A copy that follows changes to the original.
- Copying by listeners.

## Open questions

- **It comes close to what [D6](../decisions.md#d6) rules out**: separate links per listener. A copy is a mixtape of its own, which the owner shares as a whole, so D6 can stay if it says that a copy is meant for this. That is to be decided first.
- The title of the copy, such as "Summer Vibes (copy)". The link is made from the title at the first save and stays, so a copy saved before it has its own title keeps `summer-vibes-copy` as its link.
- Whether a copy starts shared, as every new mixtape does, or not shared until the owner chooses.

## Done when

- [ ] Copy on My Mixtapes makes a mixtape with the same tracks, cover and liner notes
- [ ] The copy and the original can each be changed, shared and deleted without touching the other
- [ ] D6 says how a copy fits
- [ ] The guide explains it, and tests check it
