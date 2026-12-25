---
icon: lucide/clipboard-list
---

# Functional Design

What each feature on the [roadmap](../roadmap.md) does, seen from the person who uses Mixtape Society: what they see, the rules it follows, and when it is done. How it is built is up to the pull request, and described in the developer guide once it is.

## 🧭 How to read a feature {#how-to-read}

Every feature page has the same parts:

- **Release and status** at the top.
- **Why**: the problem it solves.
- **What you see**: the feature as the owner or the listener meets it.
- **Rules**: what it does in each case, including the awkward ones.
- **Not included**: what is left out on purpose, so the feature stays small.
- **Open questions**: choices still to make before or while it is built.
- **Done when**: the checks that say the feature is finished.

The status is one of:

| Status | Meaning |
| ------ | ------- |
| **Planned** | On the roadmap; the design may still change |
| **In progress** | Being built |
| **In review** | Built, in a pull request |
| **Done** | On `master`, comes with the next release |
| **Released** | In a release; the page then describes what was released |

Each feature has an issue on GitHub that holds the work: its *Done when* list as a checklist, the discussion and the pull requests. The page stays the design. The [Mixtape Society project](https://github.com/users/mark-me/projects/3) shows all issues by status and release; the [known issues](../known-issues.md) are there too, each as an issue of its own.

## 🗓️ Features by release {#features}

| Release | Feature | Status | Issue |
| ------- | ------- | ------ | ----- |
| v1.0.0 | [Take a link back](share-withdraw.md) | Released | [#378](https://github.com/mark-me/mixtape-society/issues/378) |
| v1.0.0 | [The phone's share menu](web-share.md) | Released | [#379](https://github.com/mark-me/mixtape-society/issues/379) |
| v1.0.0 | [A mixtape on another website](embed.md) | Released | [#380](https://github.com/mark-me/mixtape-society/issues/380) |
| v1.0.0 | [What stays stable](stability-promise.md) | Released | [#381](https://github.com/mark-me/mixtape-society/issues/381) |
| v1.1.0 | [Smaller covers on My Mixtapes](browse-covers.md) | Released | [#382](https://github.com/mark-me/mixtape-society/issues/382) |
| v1.1.0 | [A random mixtape](random-mixtape.md) | Released | [#383](https://github.com/mark-me/mixtape-society/issues/383) |
| v1.1.0 | [The most recently added tracks](recently-added.md) | Released | [#384](https://github.com/mark-me/mixtape-society/issues/384) |
| v1.1.0 | [An audio cache that stays in bounds](audio-cache-limit.md) | Released | [#385](https://github.com/mark-me/mixtape-society/issues/385) |
| v1.1.0 | [A note per track](track-notes.md) | Released | [#443](https://github.com/mark-me/mixtape-society/issues/443) |
| v1.1.0 | [Background in the liner notes](background-info.md) | Released | [#444](https://github.com/mark-me/mixtape-society/issues/444) |
| v1.1.0 | [Copy a mixtape](copy-mixtape.md) | Released | [#445](https://github.com/mark-me/mixtape-society/issues/445) |
| v1.2.0 | [Side A and side B](tape-sides.md) | In review | [#467](https://github.com/mark-me/mixtape-society/issues/467) |
| v1.2.0 | [Tape length](tape-length.md) | Planned | [#468](https://github.com/mark-me/mixtape-society/issues/468) |
| v1.2.0 | [A J-card to print](j-card.md) | Planned | [#469](https://github.com/mark-me/mixtape-society/issues/469) |
| v1.2.0 | [A link to one track](track-link.md) | Planned | [#470](https://github.com/mark-me/mixtape-society/issues/470) |
