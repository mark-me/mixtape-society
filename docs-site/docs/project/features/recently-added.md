---
icon: lucide/sparkles
---

# The Most Recently Added Tracks

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v1.1.0](../roadmap.md#v110) | Planned | [#384](https://github.com/mark-me/mixtape-society/issues/384) | [D5](../decisions.md#d5), [Your Music Library](../../user/creators/collection-management.md#statistics) |

## Why

New music in a large library is easy to lose: nothing shows what came in lately. A mixtape of the most recently added tracks, kept up to date, makes them easy to hear and to share.

## What you see

A mixtape on **My Mixtapes**, made and kept up to date by the app, with the tracks added to the library most recently, newest first.

## Rules

- **Added means the file date**, as **Last Added** in the library statistics already counts it.
- **Kept up to date** when the app notices new music, and after a resync.
- **Shared like any mixtape**, with a link made from its title.

## Not included

- Other mixtapes the app fills by itself, such as by genre or year.

## Open questions

- **It clashes with [D5](../decisions.md#d5)**, whose reason is that a mixtape is chosen track by track. Either D5 is reconsidered first, or this becomes something other than a mixtape, such as a "Recently added" list in the editor's search to choose tracks from, which keeps D5 as it is.
- How many tracks, or how far back.
- Whether a listener with its link should hear a tracklist that changes under them.
- A file's date also changes when its tags are edited, so a retagged old album counts as new.
- Its tracks are prepared at every quality ahead, as for every mixtape, which fills the audio cache with each change.

## Done when

To be set once the open questions are decided.
