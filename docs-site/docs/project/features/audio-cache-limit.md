---
icon: lucide/hard-drive
---

# An Audio Cache That Stays in Bounds

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v1.1.0](../roadmap.md#v110) | Planned | [#385](https://github.com/mark-me/mixtape-society/issues/385) | [What is in the data folder](../../user/creators/installation.md#data), [Quality and caching](../../development/audio-playback/backend/quality-caching.md) |

## Why

`cache/audio/` in the data folder grows with every track converted, and has no limit. Every track of every mixtape is made ahead at High, Medium, Low and cassette quality. The owner can only empty it by hand while the app is stopped; the route that clears it by age, `POST /play/admin/cache/clear?older_than_days=`, has no button.

## What you see

- **A setting** for the largest size of the audio cache. When the cache grows past it, the app removes the versions that were used longest ago.
- **The size of the cache** in the **Collection** dialog, with a button to empty it.

## Rules

- **Last use is when a version was last sent**, kept by the app itself: many systems don't keep the time a file was last read.
- **Removed is not lost.** A track whose version was removed plays as the original until the version is made again, as after emptying the cache now.
- **Without the setting**, the cache has no limit, as now.

## Not included

- A limit on the cover caches, which stay small.

## Open questions

- What to do when the mixtapes need more than the limit: the app makes every quality of every mixtape track ahead, and would remove and make them again without end. It could stop making versions ahead past the limit, make only Medium for older mixtapes, or warn.
- The name and the unit of the setting.
- Whether emptying the cache with the button also stops making versions ahead until the next save.

## Done when

- [ ] A setting limits the size of the audio cache, and the versions used longest ago go first
- [ ] The Collection dialog shows the cache's size, with a button to empty it
- [ ] The guide explains the setting, and a test checks what is removed
