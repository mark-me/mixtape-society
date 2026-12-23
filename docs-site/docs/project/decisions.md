---
icon: lucide/scale
---

# Decisions

The choices that shape Mixtape Society, and why. Each says what it rules out: a change that does one of those things clashes with the decision. Such a change is not made quietly. Either it is dropped, or the decision is reconsidered first, here, with the reason it changed.

A decision that a test checks names the test. The others are checked when a change is reviewed.

## What the app is

### D1 · One owner, no accounts {#d1}

**Decided:** The app has one owner, who logs in with one password. Listeners need nothing but a link.

**Why:** A mixtape is given by one person to another. Accounts would make listeners sign up for a gift, and the owner run a user system.

**Rules out:** user accounts or roles in the app, accounts on a central server, a login for listeners, signing in through another service.

### D2 · No streaming services {#d2}

**Decided:** Mixtapes are made from the owner's own music files only.

**Why:** The point is music you own and chose, played from your own server.

**Rules out:** Spotify, Apple Music or other streaming services as a source, and embeds of outside players (such as Bandcamp) in the player.

### D3 · No social features, no tracking {#d3}

**Decided:** The app doesn't track, count or report on listeners, and has no social features. Something that sends what a listener plays elsewhere, such as scrobbling, is only there if that listener turns it on.

**Why:** A mixtape is private between the maker and the listener.

**Rules out:** likes, comments, following; ads; analytics or telemetry; counting how often a mixtape or QR code is opened; logging who listened; sending anything about a listener that they didn't turn on themselves.

### D4 · One music library {#d4}

**Decided:** One server serves one music library, at `MUSIC_ROOT`.

**Why:** Several libraries added much to the code and the setup for little gain (dropped in [#271](https://github.com/mark-me/mixtape-society/pull/271)). The FAQ describes how to combine folders instead.

**Rules out:** more than one library per install, or a choice of library per mixtape.

### D5 · No playlist import {#d5}

**Decided:** A mixtape is made in the editor. Playlists can be exported (`.m3u8`), not imported.

**Why:** A mixtape is chosen track by track; an import added little ([#273](https://github.com/mark-me/mixtape-society/pull/273)).

**Rules out:** importing M3U or other playlists as a mixtape.

## Sharing

### D6 · The link is made from the title, and shared per mixtape {#d6}

**Decided:** A mixtape's link is `/play/share/<slug>`, with the slug made from its title. The owner shares or withdraws a mixtape as a whole, without an end or for a day, a week or a month. A mixtape without the field `sharing` is shared without an end ([#286](https://github.com/mark-me/mixtape-society/pull/286)).

A copy of a mixtape is a mixtape of its own, with a link of its own. To share the same tracks with other people under another link, the owner copies the mixtape ([#445](https://github.com/mark-me/mixtape-society/issues/445)). A copy isn't shared until the owner shares it.

**Why:** A readable link that keeps working, and a way to take it back, without a second kind of link to manage.

**Rules out:** changing or breaking existing links; several links to one mixtape, such as one per listener; a mixtape that stops being shared without the owner choosing it. Sharing again brings the same link back: a change that gives a withdrawn mixtape a new link revisits this decision.

**Checked by:** `tests/test_sharing.py`, `tests/test_copy_mixtape.py`.

### D7 · Without a login, only shared tracks stream {#d7}

**Decided:** A visitor who isn't logged in can stream a file only if it is a track of a mixtape that is shared now. The owner can stream any file, as the editor previews them.

**Why:** The rest of the library is the owner's, not the public's. A file that may not be streamed gets 404, so a visitor can't tell which files exist.

**Rules out:** streaming or listing other files of the library without a login.

**Checked by:** `tests/test_streaming_access.py`, `tests/test_sharing.py`.

## Sound

### D8 · Even volume on the server; Original as it is {#d8}

**Decided:** At High, Medium, Low and cassette quality, the server brings every track to -16 LUFS when it makes the version, only louder or quieter as a whole. Original plays the file itself ([#278](https://github.com/mark-me/mixtape-society/pull/278)).

**Why:** Tracks from many albums differ in loudness; done once on the server, it works on every device. Original is for listeners who want the file untouched.

**Rules out:** changing the dynamics of a track (compression, limiting), and changing the Original file.

**Checked by:** `tests/test_even_volume.py`.

### D9 · A crossfade, off unless the listener turns it on {#d9}

**Decided:** The player can fade one track into the next. It is off by default, and each listener turns it on for themselves ([#281](https://github.com/mark-me/mixtape-society/pull/281)).

**Why:** True gapless playback is not possible in a browser. And a mixtape sounds as the maker put it together, unless the listener chooses otherwise.

**Rules out:** a crossfade or other change to the sound on by default.

## Data

### D10 · A restore never overwrites {#d10}

**Decided:** Restoring a backup adds the mixtapes that aren't there and leaves the ones that are as they are.

**Why:** A restore must never lose work.

**Rules out:** a restore, import or migration that replaces a mixtape that exists.

**Checked by:** `tests/test_backup.py`.

### D11 · Times in the server's local time {#d11}

**Decided:** The times a mixtape keeps (created, changed, shared until) are written in the server's local time, without a time zone.

**Why:** It is one server with one owner, and the times in the files stay readable.

**Rules out:** mixing times with and without a zone in the files. A time with a zone that is read is turned into local time.

## How it is built

### D12 · No build step for the front end {#d12}

**Decided:** The pages are plain HTML, CSS and JavaScript modules. Libraries come from a CDN at a fixed version with an `integrity` hash, and the service worker keeps them for offline use.

**Why:** Anyone can read and change the front end without a toolchain.

**Rules out:** npm builds, bundlers, frameworks that need compiling; a CDN library without a fixed version or hash.

**Checked by:** `tests/test_security.py` (versions and hashes), `tests/test_service_worker.py` (the files kept for offline use).

### D13 · CI checks every change, and a failing test is fixed, not retried {#d13}

**Decided:** Every pull request runs the unit tests, the browser tests in Chromium and Firefox, CodeQL and the security scans; they are required to merge. Actions are pinned to a commit. A test that fails now and then is fixed, or the fault it found is; it is not retried automatically. A pull request that changes only documentation skips the browser tests ([#287](https://github.com/mark-me/mixtape-society/pull/287)).

**Why:** A retry hides the faults the browser tests are there to find; two of them were real faults in the player.

**Rules out:** automatic reruns of failed tests; actions on a tag or branch instead of a commit; merging with a required check failing.

**Checked by:** the ruleset on `master`, and zizmor for the pinned actions.

### D14 · Made with an AI assistant; the owner decides {#d14}

**Decided:** Much of the code, tests and documentation is written with Claude, an AI assistant by Anthropic. The owner decides what is built and how, and every change comes as a pull request that the owner merges; the assistant never merges.

**Why:** It makes a one-person project go further, and a person stays responsible for what goes in.

**Rules out:** changes that reach `master` other than through a pull request the owner merges.

### D15 · Images for releases and the test branch; `latest` is the newest release {#d15}

**Decided:** The Docker image is published for a release tag and for the `test` branch, not for a merge to `master`. A release `v1.2.3` gets the tags `1.2.3`, `1.2`, `1` and `latest`; the `test` branch gets `test`. Every Monday the newest release is built again, with the security fixes of the base image, under `1.2`, `1` and `latest`; `1.2.3` stays as it was released. A pull request that changes what the image is made from builds it without publishing it.

**Why:** Most people run `latest`, and since 1.0 an update should keep what they have working ([What Stays Stable](../developer/stability.md)). Code on `master` has not been through a release, and a 2.0 may need update notes, which `:1` keeps away. Testing happens on `test`, so an image of `master` added nothing.

**Rules out:** `latest` pointing to anything but the newest release; publishing an image of `master`.

**Checked by:** `.github/workflows/docker-image.yml`.
