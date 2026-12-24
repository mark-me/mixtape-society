---
icon: lucide/sparkles
---

# The Most Recently Added Tracks

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v1.1.0](../changelog.md#v110) | Released: [#446](https://github.com/mark-me/mixtape-society/pull/446) | [#384](https://github.com/mark-me/mixtape-society/issues/384) | [D5](../decisions.md#d5), [Your Music Library](../../user/creators/collection-management.md#statistics) |

## Why

New music in a large library is easy to lose: nothing shows what came in lately. A list of the tracks added most recently makes them easy to hear, and to put in a mixtape.

## What you see

In the editor, as long as the search field is empty, the library shows **Recently added**: the tracks added to the library most recently, newest first. Each has the same play and add buttons as a track in the search results.

## Rules

- **Added means the file date**, as **Last Added** in the library statistics already counts it. That date also changes when a file's tags are edited, so a retagged track counts as new.
- **At most 50 tracks**, as many as a search shows.
- **As the library is** when the editor opens or the search is cleared.
- **A search takes its place**, and clearing the search brings it back.
- **With an empty library**, the editor only asks to type a search.

## Not included

- A mixtape that fills itself with these tracks. It would clash with [D5](../decisions.md#d5), as a mixtape is chosen track by track; a listener would hear a tracklist that changes, and the audio cache would fill up with each change.
- Other lists, such as by genre or year.

## Done when

- [x] The editor shows the most recently added tracks while there is no search
- [x] They can be played and added like search results
- [x] The guide mentions it, and a test checks the order
