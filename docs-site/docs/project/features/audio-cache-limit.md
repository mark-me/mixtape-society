---
icon: lucide/hard-drive
---

# An Audio Cache That Stays in Bounds

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v1.1.0](../changelog.md#v110) | Released: [#447](https://github.com/mark-me/mixtape-society/pull/447) | [#385](https://github.com/mark-me/mixtape-society/issues/385) | [What is in the data folder](../../user/creators/installation.md#data), [Quality and caching](../../developer/audio-playback/backend/quality-caching.md) |

## Why

`cache/audio/` in the data folder grows with every track converted, and had no limit. Every track of every mixtape is made ahead at High, Medium, Low and cassette quality. The owner could only empty it by hand while the app was stopped.

## What you see

- **A setting**, `AUDIO_CACHE_MAX_GB`, for the largest size of the audio cache in gigabytes. When the cache grows past it, the app removes the versions that were used longest ago.
- **The size of the cache** in the **Collection** dialog, with a button to empty it.

## Rules

- **Last use is when a version was last sent**, kept by the app itself: many systems don't keep the time a file was last read.
- **Removed is not lost.** A track whose version was removed plays as the original until the version is made again, as after emptying the cache now.
- **A mixtape that is saved gets room**: the versions used longest ago go first, but not its own.
- **When the mixtapes need more than the limit**, the app stops making versions ahead at its start, rather than removing one mixtape's versions for another's and making them again at the next start.
- **What someone listens to stays.** A version sent in the last hour is not removed, also when the owner empties the cache.
- **An emptied cache fills again** when a mixtape is saved, for its tracks, and at the next start of the app, for all of them.
- **Without the setting**, the cache has no limit, as now.

## Not included

- A limit on the cover caches, which stay small.

## Done when

- [x] A setting limits the size of the audio cache, and the versions used longest ago go first
- [x] The Collection dialog shows the cache's size, with a button to empty it
- [x] The guide explains the setting, and a test checks what is removed
