---
icon: lucide/map
---

![Roadmap](../images/roadmap.png){ align=right width="90" }

# Roadmap

Where Mixtape Society is heading. What has been built is in the [changelog](changelog.md); this page is about what comes next.

## 🚫 What NOT to add (to keep the soul of the project) {#what-not-to-add}

No accounts, no streaming services, no social features, nothing that tracks listeners, and no build step for the front end. These and the other choices that shape the app, with what each rules out, are on the [decisions](decisions.md) page: a plan that clashes with one reconsiders the decision first.

## 🗓️ Planned releases

Each release has a theme. The order can change, and a feature may move to another release when that makes sense; what is released is in the [changelog](changelog.md). ✅ marks what is on `master` already and comes with the release. **Design** links to the [functional design](features/index.md) of a feature: what it does, its rules, and when it is done. The number after it links to the feature's issue on GitHub, and the [Mixtape Society project](https://github.com/users/mark-me/projects/3) shows where each one stands, together with the [known issues](known-issues.md). A known issue that is not in a release below is not planned yet.

### 🎉 v1.0.0 · Sharing, and a promise {#v100}

From 1.0 on, an update does not break what you have: a link you gave away keeps working, your mixtapes and backups keep opening, and an install keeps running with the same settings. Until then, anything may still change.

Sharing:

- ✅ Withdraw a share link, or let it expire after a time. Sharing is what the app is for, and a link once given away couldn't be taken back · [Design](features/share-withdraw.md) · [#378](https://github.com/mark-me/mixtape-society/issues/378)
- ✅ The phone's own share menu (Web Share API) in the share dialog · [Design](features/web-share.md) · [#379](https://github.com/mark-me/mixtape-society/issues/379)
- ✅ Embed a mixtape on another site (iframe) · [Design](features/embed.md) · [#380](https://github.com/mark-me/mixtape-society/issues/380)

The promise ([design](features/stability-promise.md), [#381](https://github.com/mark-me/mixtape-society/issues/381)):

- ✅ [A test](contributing.md#-testing) that upgrades the data of every release from v0.11.0 on (mixtapes, covers, preferences, a backup) and checks that every mixtape still opens and plays; a change to how a mixtape is stored comes with a migration
- ✅ The guides describe what the app does, and nothing it doesn't: every promised feature checked against the app
- ✅ [A page](../development/stability.md) for developers and self-hosters on what stays stable: the share and play URLs, the mixtape and backup formats, the environment variables and the folders in `DATA_ROOT`. These change only in a new major version

The fixes for these [known issues](known-issues.md); where it says **Decision**, the choice comes first:

- ✅ Tracks in OGA, MP4 or WMA files play offline, as the others do · [#387](https://github.com/mark-me/mixtape-society/issues/387)
- ✅ The cover of a mixtape that is no longer shared can no longer be fetched, as its other files can't · [#410](https://github.com/mark-me/mixtape-society/issues/410)
- ✅ A mixtape without a cover of its own shows the default cover on every page · [#389](https://github.com/mark-me/mixtape-society/issues/389)
- ✅ A mixtape on an iPhone's home screen gets its cover as the icon, as on Android · [#388](https://github.com/mark-me/mixtape-society/issues/388)
- ✅ A backup with a damaged file is restored without it, and says so, rather than ending in a server error · [#411](https://github.com/mark-me/mixtape-society/issues/411)
- ✅ A music file the app may not read is left out of the library, as a folder it may not read is, and the log names it · [#391](https://github.com/mark-me/mixtape-society/issues/391)
- ✅ The gift's **Save "From" name as default** says what it saves · [#390](https://github.com/mark-me/mixtape-society/issues/390)
- ✅ Right after a start, the app says indexing is done only once the resync is done · [#397](https://github.com/mark-me/mixtape-society/issues/397)
- ✅ A mixtape installed on Android gets its cover as a square icon, and the default cover without one · [#401](https://github.com/mark-me/mixtape-society/issues/401)
- ✅ A track tapped while the player page loads plays, as the tracklist no longer moves under the tap · [#406](https://github.com/mark-me/mixtape-society/issues/406)
- ✅ An address with a slug no mixtape can have, too long or with a null byte, is not found, rather than a server error · [#409](https://github.com/mark-me/mixtape-society/issues/409)

### 🖼️ v1.1.0 · Browsing & housekeeping {#v110}

- Smaller covers on the browse page, made by size as the cover cache already does for album covers · [Design](features/browse-covers.md) · [#382](https://github.com/mark-me/mixtape-society/issues/382)
- A "random mixtape" button on the browse page · [Design](features/random-mixtape.md) · [#383](https://github.com/mark-me/mixtape-society/issues/383)
- A mixtape of the most recently added tracks, kept up to date · [Design](features/recently-added.md) · [#384](https://github.com/mark-me/mixtape-society/issues/384)
- Clean up the audio cache by size or by last use (LRU), next to emptying it by hand · [Design](features/audio-cache-limit.md) · [#385](https://github.com/mark-me/mixtape-society/issues/385)

## 💡 Ideas

Ideas not planned in a release yet, such as a J-card to print with a gift, are on the [ideas](ideas/ideas.md) page.
