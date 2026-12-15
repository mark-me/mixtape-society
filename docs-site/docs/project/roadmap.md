---
icon: lucide/map
---

![Roadmap](../images/roadmap.png){ align=right width="90" }

# Roadmap

Where Mixtape Society is heading. What has been built is in the [changelog](changelog.md); this page is about what comes next.

## 🚫 What NOT to add (to keep the soul of the project) {#what-not-to-add}

No accounts, no streaming services, no social features, nothing that tracks listeners, and no build step for the front end. These and the other choices that shape the app, with what each rules out, are on the [decisions](decisions.md) page: a plan that clashes with one reconsiders the decision first.

## 🗓️ Planned releases

Each release has a theme. The order can change, and a feature may move to another release when that makes sense; what is released is in the [changelog](changelog.md).

### 🎉 v1.0.0 · Sharing, and a promise

From 1.0 on, an update does not break what you have: a link you gave away keeps working, your mixtapes and backups keep opening, and an install keeps running with the same settings. Until then, anything may still change.

Sharing:

- ✅ Withdraw a share link, or let it expire after a time. Sharing is what the app is for, and a link once given away couldn't be taken back
- ✅ The phone's own share menu (Web Share API) in the share dialog
- ✅ Embed a mixtape on another site (iframe)

The promise:

- ✅ [A test](contributing.md#-testing) that upgrades the data of every release from v0.11.0 on (mixtapes, covers, preferences, a backup) and checks that every mixtape still opens and plays; a change to how a mixtape is stored comes with a migration
- ✅ The guides describe what the app does, and nothing it doesn't: every promised feature checked against the app
- A page for developers and self-hosters on what stays stable: the share and play URLs, the mixtape and backup formats, the environment variables and the folders in `DATA_ROOT`. These change only in a new major version

### 🖼️ v1.1.0 · Browsing & housekeeping

- Smaller covers on the browse page, made by size as the cover cache already does for album covers
- A "random mixtape" button on the browse page
- A mixtape of the most recently added tracks, kept up to date
- Clean up the audio cache by size or by last use (LRU), next to clearing it by hand or by age as now

## 💡 Ideas

Ideas not planned in a release yet, such as a J-card to print with a gift, are on the [ideas](ideas/ideas.md) page.
