---
icon: lucide/map
---

![Roadmap](../images/roadmap.png){ align=right width="90" }

# Roadmap

Where Mixtape Society is heading. What has been built is in the [changelog](changelog.md); this page is about what comes next.

## 🚫 What NOT to add (to keep the soul of the project) {#what-not-to-add}

No accounts, no streaming services, no social features, nothing that tracks listeners, and no build step for the front end. These and the other choices that shape the app, with what each rules out, are on the [decisions](decisions.md) page: a plan that clashes with one reconsiders the decision first.

## 🗓️ Planned releases

Each release has a theme. The order can change, and a feature may move to another release when that makes sense; what is released is in the [changelog](changelog.md). ✅ marks what is on `master` already and comes with the release. **Design** links to the [functional design](features/index.md) of a feature: what it does, its rules, and when it is done. The number after it links to the feature's issue on GitHub, and the [Mixtape Society project](https://github.com/users/mark-me/projects/3) shows where each one stands, together with the [known issues](known-issues.md). A known issue without a release is under [Not planned yet](#not-planned).

### 🚑 v1.1.1 · Hotfix {#v111}

- ✅ On a locked Android phone, the next track sounds without unlocking the phone · [#473](https://github.com/mark-me/mixtape-society/issues/473)

### 📼 v1.2.0 · The cassette itself {#v120}

- Side A and side B: the maker chooses where side B starts, and the listener turns the tape over in the cassette view · [Design](features/tape-sides.md) · [#467](https://github.com/mark-me/mixtape-society/issues/467)
- A tape length, C60 or C90, with the minutes left on each side in the editor · [Design](features/tape-length.md) · [#468](https://github.com/mark-me/mixtape-society/issues/468)
- A J-card to print: the inlay of a cassette case, with the cover, the tracks and a QR code · [Design](features/j-card.md) · [#469](https://github.com/mark-me/mixtape-society/issues/469)
- A link that opens the mixtape at one track · [Design](features/track-link.md) · [#470](https://github.com/mark-me/mixtape-society/issues/470)
- Podman: check that the image runs under it, and describe it in the installation guide · [#471](https://github.com/mark-me/mixtape-society/issues/471)

### 📌 Not planned yet {#not-planned}

The [known issues](known-issues.md) without a release:

- Every track plays on a Chromecast, whatever its format, also before its Medium version is made; waits for a test on a real Chromecast · [#386](https://github.com/mark-me/mixtape-society/issues/386)
- A Pillow version that does not crash on a crafted image; waits for a Pillow release with the fix · [#438](https://github.com/mark-me/mixtape-society/issues/438)

## 💡 Ideas

Ideas not planned in a release yet, such as a spoken introduction before the first track, are on the [ideas](ideas/ideas.md) page.
