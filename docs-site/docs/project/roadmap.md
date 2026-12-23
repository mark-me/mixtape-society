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

### 🖼️ v1.1.0 · Browsing & housekeeping {#v110}

- Smaller covers on the browse page, made by size as the cover cache already does for album covers · [Design](features/browse-covers.md) · [#382](https://github.com/mark-me/mixtape-society/issues/382)
- A "random mixtape" button on the browse page · [Design](features/random-mixtape.md) · [#383](https://github.com/mark-me/mixtape-society/issues/383)
- A mixtape of the most recently added tracks, kept up to date · [Design](features/recently-added.md) · [#384](https://github.com/mark-me/mixtape-society/issues/384)
- Clean up the audio cache by size or by last use (LRU), next to emptying it by hand · [Design](features/audio-cache-limit.md) · [#385](https://github.com/mark-me/mixtape-society/issues/385)

The fix for this [known issue](known-issues.md), which starts with a test on a real Chromecast:

- Every track plays on a Chromecast, whatever its format, also before its Medium version is made · [#386](https://github.com/mark-me/mixtape-society/issues/386)

The fix for this [known issue](known-issues.md#collection):

- Searching in the editor keeps working after the tags or the content of a file change · [#434](https://github.com/mark-me/mixtape-society/issues/434)

## 💡 Ideas

Ideas not planned in a release yet, such as a J-card to print with a gift, are on the [ideas](ideas/ideas.md) page.
