---
icon: lucide/history
---

![Changelog](../images/changelog.png){ align=right width="90" }

# Changelog

All notable changes to Mixtape Society are documented here. We follow [Semantic Versioning](https://semver.org/) and the spirit of [Keep a Changelog](https://keepachangelog.com/).

Each release rewinds and fast-forwards your mixtape experience—just like a real cassette! 🎧

## 🚧 Unreleased

### ✨ Added

- Split a mixtape into a side A and a side B in the editor. The player shows the sides, and in the cassette view the music stops after side A until the listener turns the tape over, or plays on with **AUTO-REVERSE** on ([#467](https://github.com/mark-me/mixtape-society/issues/467))

- The editor shows how long a mixtape is. Choose a C60 or a C90, and it shows the minutes left on each side and marks the tracks that don't fit; you can still save ([#468](https://github.com/mark-me/mixtape-society/issues/468))

- Print a J-card, the paper inlay of a cassette case, from the **Share Mixtape** dialog: a PDF with the cover, the tracks, a QR code and, if you like, two names and the liner notes ([#469](https://github.com/mark-me/mixtape-society/issues/469))

- Copy a link to one track in the player. It opens the mixtape at that track, and the play button starts there ([#470](https://github.com/mark-me/mixtape-society/issues/470))

- The version of the app is at the foot of each page, next to the year, and no longer shows when you point at the logo. A phone, where you can't point, now shows it too

### 🩹 Fixed

- The help in the app loads nothing from outside any more. On each page it still asked GitHub how many stars the project has; the number is gone from its header

## 📦 v1.1.1 {#v111}

<span class="md-tag">Release</span>

**🗓️** 2026-12-25

### 🩹 Fixed

- On a locked Android phone, the next track went silent a few seconds after it began, until you unlocked the phone. The music now plays on from track to track, also in the embedded player ([#473](https://github.com/mark-me/mixtape-society/issues/473))

[Changes since last version](https://github.com/mark-me/mixtape-society/compare/v1.1.0...v1.1.1)

## 📦 v1.1.0 {#v110}

<span class="md-tag">Release</span>

**🗓️** 2026-12-24

### ✨ Added

- **Random** on **My Mixtapes** opens the player of a mixtape picked at random, from all of them or from the ones your search shows ([#383](https://github.com/mark-me/mixtape-society/issues/383))

- The editor lists the tracks added to your library most recently, until you search. Play them or add them to the mixtape from there ([#384](https://github.com/mark-me/mixtape-society/issues/384))

- Set a limit to the audio cache with `AUDIO_CACHE_MAX_GB`: the converted tracks used longest ago go first. The **Collection** dialog shows the size of the cache, with a button to empty it ([#385](https://github.com/mark-me/mixtape-society/issues/385))

- Write a short note on a track in the editor, such as why it is on the tape. The player shows it while that track plays, also offline and in the cassette view ([#443](https://github.com/mark-me/mixtape-society/issues/443))

- Look up an artist, album or track on Wikipedia while you write liner notes, and add the start of the article with its source. It is off until you set `WIKIPEDIA_LANGUAGE`, for example to `en` ([#444](https://github.com/mark-me/mixtape-society/issues/444))

- Copy a mixtape on **My Mixtapes**, to make a variant of it or to share it under a link of its own. The copy isn't shared until you share it ([#445](https://github.com/mark-me/mixtape-society/issues/445))

- In liner notes, a backslash before a track reference, as in `\#1`, keeps it as you wrote it

### 🔄 Changed

- The image `latest` is now the newest release, not the newest code on `master`, so `docker compose pull` gives you only releases. Each release also gets the tags `1` and `1.0`: with `:1` you get every 1.x release but never a 2.0, which may need update notes. The image `master` is no longer made

- `latest`, `1` and `1.0` are built again every Monday from the newest release, so they get the security fixes of Debian, the image's base, between releases. A tag such as `1.0.0` stays the image it was released as

- The help in the app is now the user guide alone, with the version at the foot of each page. The pages for developers and about the project are on [GitHub Pages](https://mark-me.github.io/mixtape-society/), where a link in the guide to one of them now goes

- The docs' addresses end in a folder now, such as `user/creators/editor/` instead of `user/creators/editor.html`, and the pages for developers are under `developer/`. The old addresses, in the app's help and on GitHub Pages, go to the new ones

- **My Mixtapes** loads faster: it shows each cover from a small version made for it, rather than the full cover ([#382](https://github.com/mark-me/mixtape-society/issues/382))

### 🩹 Fixed

#### Editor & search

- A mixtape titled "Search" or "Preferences" can be opened in the editor again after you saved it ([#449](https://github.com/mark-me/mixtape-society/issues/449))

- Searching in the editor works after the tags or the content of a music file change. Before, a search that matched such a track failed until **Reset Database**. The update repairs the search index of your library at its first start, without indexing your music again ([#434](https://github.com/mark-me/mixtape-society/issues/434))

- The liner notes of a mixtape show under **Write** when you open them. The field looked empty until you clicked in it ([#457](https://github.com/mark-me/mixtape-society/issues/457))

#### Sharing

- QR codes have the Mixtape Society logo in the middle. It was left out of every code ([#458](https://github.com/mark-me/mixtape-society/issues/458))

#### Player

- The cassette view shows the title of the track when you go on with a mixtape you listened to before. It showed "Mixtape" until the next track

- The tape in the cassette view shows the number of the track that plays, and side B for the second half of the mixtape. It showed track 0 and side A for every track ([#448](https://github.com/mark-me/mixtape-society/issues/448))

- The title of the track that plays is readable in the track list in the light theme too. It was white on a light background

[Changes since last version](https://github.com/mark-me/mixtape-society/compare/v1.0.0...v1.1.0)

---

## 📦 v1.0.0 {#v100}

<span class="md-tag">Release</span>

**🗓️** 2026-12-22

From this version on, an update keeps what you have working: the links you gave away, your mixtapes and backups, and your settings. [What Stays Stable](../developer/stability.md) lists them.

### ✨ Added

- A page on [what stays stable](../developer/stability.md) from version 1.0 on: the links listeners get, the mixtape files and backups, the settings and the data folder. These change only in a new major version, with update notes

- When a version changes the layout of the library database, the app makes it again from the music folder at its start, so an update needs no **Reset Database**

- Put a mixtape on your own website or blog: the **Embed** tab in the share dialog gives the code for a small player, with the cover, the tracklist and play controls, and a preview of it. It plays while the mixtape is shared

- **Share…** in the share dialog opens the phone's own share menu, so you can send the link or a gift link straight to a chat app, a message or an email. It shows on phones and other devices with such a menu; **Copy Link** stays

- Stop sharing a mixtape, or share it for a day, a week or a month: from the share button, on the browse page or in the player. A listener with the link then sees that the mixtape is no longer shared, and its gift links, playlist and tracks stop too; you can still play it yourself, and the browse page shows which mixtapes are not shared. A mixtape is shared without an end until you choose otherwise, so every link given away so far keeps working

- In the editor's search, an artist or album says how many of its albums or tracks match the search too, such as "2 matching tracks", so you see where the word is before you open it

- Download a whole mixtape for offline listening, before a trip: **Download for offline** in the player says how much it downloads, counts the tracks as they come in, and then says **Available offline**. When the mixtape is opened again, it checks that the browser kept every track, and offers to download what is missing

### 🩹 Fixed

#### Player

- A listener who had opened a mixtape before kept seeing its old cover after you changed it. The player now asks the server for the cover whenever it can be reached
- The tracklist moved down when **Download for offline** appeared, just after the page opened, so a tap on a track at that moment could land on the heading above it and do nothing. The button keeps its place now, also while it is hidden
- **Play mixtape** moved aside when **Download for offline** appeared next to it, just after the page opened, so a click at that moment could miss it. The download button has a line of its own now
- A message asked for just as another closed could stay on screen for good, and a message pushed aside by an app message (such as "back online") was lost. Each message now goes away in its time, and one pushed aside shows again afterwards
- Cancelling the sleep timer while it waited for the track to end didn't hold: the music still stopped at the end of the track. It plays on now, also when you set a new time instead
- High and Low quality now play at their own size and at the even volume: the server makes them ahead, as it already did Medium and the cassette sound. Before, a listener who chose High or Low got the original file. At the first start after the update, the app makes them for the mixtapes you have, in the background and one file at a time. The audio cache takes about twice the room it did
- Cassette mode filled the whole screen on a computer when the browser window was narrow, and didn't on an iPad. It fills the screen on a phone or tablet now, and never on a computer
- At the bottom of the player page, the footer lay over the player bar and took the clicks meant for its audio controls
- A mixtape without a cover of its own looked different on each page: My Mixtapes showed a music note, the Playful gift the title, and the player and the embedded player no cover at all. Every page shows the app's default cover now, as the editor and the Elegant gift already did, and so does the link preview of a gift
- The player page said when a mixtape last changed with a Dutch word ("om") in the English text
- Pausing just as the player moved on to the next track by itself, as it does at the start of a crossfade, didn't hold: the player started the track again a moment later

#### Sharing & gifts

- An address with a slug no mixtape can have, such as one of 300 characters or with a null byte, gave a server error and a traceback in the log, also without a login: the share and gift links, the embedded player, the playlist, the manifest, the icons, the QR codes, the share picture and the track addresses. It answers that the page isn't found now
- **Copy Link** in the share dialog could say the link was copied when the browser hadn't copied it. It says that copying failed now
- A shared link to a mixtape without a cover of its own could show no picture in a chat app: the page named the picture by a relative address. It names a full address now, and the Twitter card shows the same picture as other link previews
- A listener who had opened a gift link before kept seeing that gift page as it was then, also after you changed the mixtape or stopped sharing it. A gift page now comes from the server whenever it can be reached, and shows offline only when it can't
- An elegant gift for a mixtape without a cover tried to load a picture from another website; it shows the default cover now
- The QR code of a mixtape that is no longer shared could still be fetched without a login, with its title and cover; like the mixtape's other files, it now answers that the mixtape is no longer shared
- The gift's **Save "From" name as default** also saved the unwrap style you chose, which its label didn't say. It is called **Save "From" name and style as default** now
- A gift page showed the liner notes as written, with the Markdown marks and the track references such as `#3`; it shows them as the player does now
- A gift QR code saved with **Download QR** opened the gift without the names and the note; it opens the gift as you made it now, as the code in the dialog and the copied link already did
- A QR code link with a `size` that is no whole number, such as `?size=abc`, gave a server error; it gives the code in its usual size now
- The cover of a mixtape you stopped sharing could still be fetched without a login, as a picture and as the share picture, though its QR code and icon no longer could. It answers that the mixtape is no longer shared now

#### Editor & search

- Right after a start, the app could show the library as it was before it stopped, then switch to the indexing page: the resync said it ran only once its thread did. The app says the resync runs from the moment it starts
- A music file the app may not read showed in the search under its file name, without its tags, and didn't play when added to a mixtape. It is left out of the library now, as a folder the app may not read already was, and the log names it
- In the editor, the track count lost its brackets when you added a track, until the list was drawn again. It keeps them now
- **Generate Composite** failed with an error when one of the album covers couldn't be read. It leaves that cover out now, and a missing cover no longer leaves an empty square in the grid
- In the editor's search, a slow answer to what you typed before could replace the results of what you typed after it. The newest search now always shows its own results
- Saving a new mixtape again, after the answer to the first save got lost on the way, made a second copy of it; it changes the mixtape the first save made now
- Opening the editor at the address of a mixtape that doesn't exist, such as an old or mistyped link, showed an empty editor, and only saving said "Mixtape not found", with the work lost. It says the page is not found straight away now
- The login field said "Wachtwoord", and the editor's **Save** button had the tooltip "Playlist opslaan": both are in English now
- In the editor, the search help and the empty preview player showed garbled characters (`â€“`, `â€”`) where dashes belong
- The editor's search sometimes matched letters inside a word, such as `se` in *Browser*: an album could then show up in place of the track you looked for, while the same letters found nothing in another search. The search now finds words by how they start, and marks and counts only those matches
- In a large library, the editor's search could miss tracks while you typed on: `sec` typed after `se` found less than `sec` typed at once. Each search now looks through the whole library
- The editor's search found nothing for a name typed without its accents, such as `beyonce` for *Beyoncé*; accents don't count now, and the match is marked
- The editor's search put artist, album and track names from your music files into the page as HTML: a tag holding HTML, such as `<img src=x onerror=...>`, could run a script in your editor. The names are shown as text now
- Restoring a backup with a damaged file in it ended in an error page, without saying what had been restored. The damaged file is left out now, and the message counts it with the files that could not be read

#### Casting & Android

- On Android the lock screen and car display got the smallest size of the cover, said to be large, so it could look blurry. They now get each size the player makes
- When you started or stopped casting while the sleep timer waited for the end of the track, the timer kept waiting where the music no longer played, and the music played on. It now stops the music at the end of the track, wherever it plays
- The sleep timer didn't stop a Chromecast: the music played on there. It now pauses the Chromecast, at the end of its track if you asked for that
- When you stopped casting, the player started the track again from its beginning, and played even when the Chromecast was paused. It now carries on from where the Chromecast was, and stays paused if it was
- Casting to a Chromecast works again: the **Cast** button didn't show, and a cast started from the browser's own menu stayed silent. Casting now carries on from the track and the moment you were at, instead of the first track
- Shuffle and repeat now carry over to a Chromecast, also when you change them while casting: before, the Chromecast played the mixtape in its own order and stopped at the end

#### Offline & the installed app

- Tracks in OGA, MP4 or WMA files didn't play offline: the player neither kept them when they were played nor played them from what **Download for offline** kept, while it said **Available offline**. They are kept and play offline now, as tracks in the other formats
- Seeking in a track downloaded for offline listening could fail in a browser that asked for a part ending past the file, or for the last bytes of the track. The player now answers those parts as the server does
- A mixtape installed on Android got its cover as an icon as it was, said to be a 512-pixel square though a cover needn't be square or that size, and a mixtape without a cover got the app's icon. It gets its cover cut to a square of each size Android asks for now, and the default cover without one
- A mixtape added to the home screen of an iPhone or iPad got the app's icon, so several mixtapes there could be told apart only by name. It gets its cover now, as on Android, cut to a square; a mixtape without a cover gets the default cover
- The player held back the browser's own offer to install a mixtape as an app, to show a button of its own that no page had. The browser may offer it again now; installing from the browser's menu works as before

#### Installation

- The commented-out build section in `docker/docker-compose.yml` built from the `docker` folder, so turning it on gave a failing build. It builds from the project folder now

### 🔒 Security

- Saving a mixtape in the editor took its slug as sent, so a request from a logged-in owner with `..` in the slug could overwrite a JSON file outside the mixtapes folder and write a cover next to it. Every mixtape file is now kept in its folder.
- The cover address `/api/covers/<folder>` could be led out of the music folder with `..` in the folder: anyone, without a login, could then read a cover image or the art in an audio file from any folder the app can read, and have it kept in the cover cache. It now only looks in the music folder.
- The share picture of a mixtape, `/og/cover/<file>`, drew its logo at any size asked for with `scale`, without a login, so one request could keep the server busy and take a lot of memory. `scale` is now at most 1 and `margin` at most 300; anything else is refused before drawing.

### 🗑️ Removed

- The address `/manifest.json`: no page used it. Each mixtape keeps its own, at `/play/share/<slug>/manifest.json`

- The address `/mixtapes/play/<slug>`, which sent the owner on to the player page: no page linked to it. The player page is at `/play/share/<slug>`
- The cover address by folder, `/api/covers/<folder>?size=<size>`: nothing in the app used it. Covers stay at `/covers/<file>`, in the same sizes

- The Gift tab no longer offers "Show full tracklist after unwrapping": it changed nothing, as a gift always opens the player with its tracklist

[Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.11.0...v1.0.0)

---

## 📦 v0.11.0 {#v0110}

<span class="md-tag">Release</span>

**🗓️** 2026-12-10

### ✨ Added

- Crossfade in the player: turn it on with the button next to repeat, and each track fades into the next over the last six seconds. It is off unless you turn it on, the player remembers your choice, and a pause or a track you pick stops the fade. Not on iPhone and iPad, where a page can't set the volume
- Covers open large in the player: click the mixtape's cover at the top, or the cover of the track that plays, which now shows in the player bar next to its title
- One volume for the whole mixtape: at High, Medium and Low quality and in cassette mode, every track is brought to the same loudness (-16 LUFS), so you don't reach for the volume between songs from different albums. Each track is only made louder or quieter as a whole, so its dynamics stay as they are, and a quiet track is never raised so far that it clips. Original plays the file as it is. At startup the server makes the versions of saved mixtapes again in the background

### 🔄 Changed

- MP3, M4A, OGG and WMA tracks are now made into a version at the quality asked for too, as FLAC tracks already were, which is how they get the even volume; a track is never given a higher bitrate than it has. Original still plays the file itself
- Pull requests run browser tests in Chromium and Firefox: a listener plays a mixtape, skips, seeks and plays on to the next track, plays it again offline, and opens a shared link and a gift

### 🩹 Fixed

- The player page reloaded when its service worker took over: on a first visit, and after every new version of the app, also while music was playing, which stopped it. A new version now shows a message with a button to reload when you choose
- A click on Play or on a track before the player had loaded did nothing; the play buttons are now disabled until the player is ready
- The switch between the modern and the cassette view lay on top of every dialog, such as the share dialog
- A check for a new version of the app that failed, without a connection for instance, left an error in the page; the next check now simply tries again

[Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.10.0...v0.11.0)

---

## 📦 v0.10.0 {#v0100}

<span class="md-tag">Release</span>

**🗓️** 2026-12-09

??? note "What changed in v0.10.0"

    ### ✨ Added

    - Backup of your mixtapes: from the Backup menu on My Mixtapes you download all mixtapes, their covers and your gift preferences as one `.zip`, and restore it on this server or another. A restore never overwrites: mixtapes that are already there are left as they are, and it tells you which tracks of the restored mixtapes are not in this server's music library
    - A playlist (`.m3u8`) of a mixtape, from the player page or the mixtape's card, to play it in another player such as VLC; it links to the tracks on the server
    - Keyboard shortcuts in the player: Space or K to play or pause, the arrow keys or J and L for the previous and next track, M to mute, S for shuffle, R for repeat, T for the sleep timer and 0 to 9 to jump within the track. The user guide already listed shortcuts, but the player did not have them

    ### 🔒 Security

    - An upload too large for the app is refused before it is read: at most 64 MB for a mixtape with its cover and 1 GB for a backup. A cover with more than 50 million pixels is no longer decoded, as a small file can unpack into an image too large for the server's memory, and the editor refuses a cover image over 32 MB straight away

    [Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.9.5...v0.10.0)

---

## 📦 v0.9.5 {#v095}

<span class="md-tag">Release</span>

**🗓️** 2026-12-09

??? note "What changed in v0.9.5"

    ### ✨ Added

    - Help buttons in the app: a small question mark beside the editor's search, track list, cover and liner notes, the share and gift options, the collection's statistics and resync, the indexing page and the player's quality menu opens the user guide in a new tab, on the section about that part
    - The help that comes with the app shows at the foot of each page the version of the app it belongs to

    ### 🔄 Changed

    - Each page and section in the help's menu now has an icon. Each section of the developer documentation opens on an overview of its own, so the address of seven pages there has changed (for instance `music-collection/overview` is now `music-collection/`)

    ### 🩹 Fixed

    - Each time a track started, the server read the whole file into memory to send it, for every listener; it now sends it from the file in parts. Asking for the last part of a track (as some players do to read its tags) or for more than there is now gets that part too, rather than the wrong bytes or an error
    - The "Play mixtape" button on a shared mixtape did nothing; it starts the mixtape again, and pauses and resumes it, and says which it will do ("Play mixtape", "Pause" or "Resume")
    - Seeking or skipping in a track the player had not saved yet made the browser fetch the whole track again each time, and could report an unexpected error in the service worker; the player now gets that part of the track straight from the server, while the whole track is saved once in the background for offline play
    - A notice that was closed while another was showing caused an error, and a visitor's player asked for the gift settings of the mixtape's maker, which only the maker has
    - On the player and the gift pages, the help button in the menu opened the guide for creating mixtapes when you were logged in; it now opens the guide for listening, as those pages are about listening
    - The covers the player shows on the lock screen and in the car (such as Android Auto) were not found, as their smaller sizes were never made; they are now made from the album's cover when they are first asked for
    - When a track could not be loaded, for instance when you skipped or seeked while it was still being saved for offline play, the browser reported an unexpected error in the service worker; the player now gets an answer it can handle
    - The liner notes preview in the editor left track references such as `#1` as they were written, and its eye button showed `[object HTMLDivElement]`; both now show the notes as the player does

    [Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.9.4...v0.9.5)

---

## 📦 v0.9.4 {#v094}

<span class="md-tag">Release</span>

**🗓️** 2026-12-08

??? note "What changed in v0.9.4"

    ### ✨ Added

    - What the browser's security policy would block is now reported to the app and logged as a warning, so pages that still break it show up in the log, from any visitor, before the policy is enforced

    ### 🔄 Changed

    - The New, Clear Search and Show All Mixtapes buttons on the mixtapes page are links now, so you can also open them in a new tab

    ### 🩹 Fixed

    - The elegant gift preview in the share dialog showed an empty polaroid, as its cover came from a site that no longer exists; it now shows the cassette cover. In the playful preview, the "Tap to unwrap" hint no longer hides behind the Reset and Next Step buttons
    - Track references such as `#1` and `#2-4` in liner notes showed "undefined" instead of the track's title, in the player and in the editor's preview

    ### 🔒 Security

    - The mixtapes page and the gift previews in the share dialog no longer run inline scripts, which the browser's security policy reports, and would block once it is enforced. The gift previews also load their styles in the same pinned, checked versions as the rest of the app
    - The editor no longer runs an inline script, and its liner notes toolbar no longer loads Font Awesome from an outside site: its buttons use the app's own Bootstrap icons
    - The player, the indexing page and the database error page no longer run inline scripts either, so no page of the app does. The policy now also lets the service worker fetch the files it keeps from the CDN for offline play, which it would otherwise block once enforced

    [Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.9.3...v0.9.4)

---

## 📦 v0.9.3 {#v093}

<span class="md-tag">Release</span>

**🗓️** 2026-12-08

??? note "What changed in v0.9.3"

    ### 🩹 Fixed

    - The progress window for caching a mixtape's tracks could get stuck for five minutes when the server could no longer report progress; it now says so and can be closed at once. The caching itself goes on in the background
    - The app could keep showing "Your music library is being indexed" for good, with a total of -1, after indexing was stopped by a restart or ran into an error. It now clears that at its start and after a failed run, and the resync after lost file changes no longer waits for indexing that no longer runs
    - Changes to the music folder while the app was not running are now picked up when it starts, as the "Start resync of DB" message at the start already said
    - The indexing speed is right again: a new run no longer counts from the start time of an earlier one
    - With a large collection, the app resynced it every 35 seconds without end, logging "File changes were lost to an inotify queue overflow" each time. Watching the music folder now only counts changes, not reading, so it no longer overflows when it starts or while another program plays your music
    - A file added, changed or removed in the music folder now shows up in the app within seconds, instead of only at the next resync
    - Renamed or moved files and folders in the music folder are now followed right away, including downloads that get their music name when they are complete; until now they only showed up under their new name after a resync
    - Each line in the Docker log appeared twice
    - A resync no longer removes tracks from the app when the music folder is not there yet (such as a disk or share that is mounted after the app starts), seems empty, or has a folder it cannot read; they stay until a resync that can read everything

    ### 🔒 Security

    - Error messages no longer show the server's internal error details; those only go to the log
    - `python app.py` no longer starts in debug mode, whose debugger runs any code it is sent. Set `FLASK_DEBUG=1` to turn it on; the server then only listens on your own computer

    [Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.9.2...v0.9.3)

---

## 📦 v0.9.2 {#v092}

<span class="md-tag">Release</span>

**🗓️** 2026-12-04

??? note "What changed in v0.9.2"

    ### 🩹 Fixed

    - Saved mixtapes opened offline couldn't load the libraries they need from the cache, so liner notes and styling failed to show
    - Building the Docker image could fail for up to a week after Debian released a security fix, because the image kept the Debian updates from the start of the week. Each build now fetches them again once a day
    - Saved mixtapes didn't play offline: the player's own scripts, styles and images weren't served from the offline cache, and most of the player's scripts weren't cached at all

    ### 🔒 Security

    - Updated DOMPurify, which cleans up liner notes before they are shown, to 3.5.1 to close two reported weaknesses. Mixtape Society doesn't use the setting they affect, so liner notes were not at risk
    - The offline cache now keeps the same DOMPurify version the pages load, instead of an older one
    - The Docker image includes Debian's latest security fixes, including:
        - OpenSSL 3.5.10, against two ways to overload a server over QUIC
        - Kerberos (krb5) 1.21.3-5+deb13u2, against fourteen weaknesses, mostly ways to crash or slow down a Kerberos server
        - Zstandard 1.5.7+dfsg-1+deb13u1, against leaking leftover memory contents while decompressing

    [Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.9.1...v0.9.2)

---

## 📦 v0.9.1 {#v091}

<span class="md-tag">Release</span>

**🗓️** 2026-11-19

??? note "What changed in v0.9.1"

    ### 🔄 Changed

    - Updated dependencies, including gunicorn 27

    ### 🩹 Fixed

    - The music folder watcher could keep overflowing and stop noticing changes, with the log full of "Inotify queue overflowed" warnings
    - Changes to the music folder that the watcher missed now lead to a resync, so they no longer go unnoticed until a manual one
    - A resync now also reads files again whose tags changed, not only new and removed files
    - No more rate limit warning at every start

    [Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.9.0...v0.9.1)

---

## 📦 v0.9.0 {#v090}

<span class="md-tag">Release</span>

**🗓️** 2026-11-16

!!! warning "Before you upgrade"
    - **Behind a reverse proxy** (Traefik, Nginx, Caddy, Tailscale Funnel), set `TRUSTED_PROXIES=1`. Without it, all visitors share the limit of 5 login attempts a minute. See the [installation guide](../user/creators/installation.md).
    - **Shared links to single tracks** only play for tracks in a saved mixtape; links to other files in your collection now answer "not found".
    - **On first start**, the app makes the cassette version of every track in your mixtapes in the background, which takes a while and roughly doubles the space the audio cache uses. Until a track's version is ready, it plays without the tape sound.

??? note "What changed in v0.9.0"

    ### ✨ Added

    - Cassette mode now also sounds like a cassette: a TDK D90, with tape hiss, a slight wobble and a little less treble
    - `TRUSTED_PROXIES` setting, so the login limit counts each visitor separately behind a reverse proxy
    - Security checks on every pull request: CodeQL, the libraries loaded from CDNs, and the workflows themselves

    ### 🔄 Changed

    - Without a login, only tracks in a saved mixtape can be streamed; the owner can still stream everything
    - Libraries loaded from CDNs have fixed versions and integrity hashes
    - The Docker image picks up Debian's security updates every week
    - Updated dependencies

    ### 🩹 Fixed

    - The "No mixtapes found" message in the mixtape search never showed
    - An audio file that was still being written could be served from the cache
    - The second, never-working copy of Bootstrap at the bottom of every page is gone

    ### 🔒 Security

    - A gift link's note could run a script on your server's site, with your rights when you were logged in
    - The audio cache could be cleared without logging in
    - DOMPurify, which makes liner notes safe to show, updated to 3.4.17 for known bypasses
    - The mixtape search could put the search text into the page as HTML
    - The help pages could reveal whether a folder outside the documentation exists

    [Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.8.2...v0.9.0)

---

## 📦 v0.8.2 {#v082}

<span class="md-tag">Release</span>

**🗓️** 2026-11-11

??? note "What changed in v0.8.2"

    ### 🩹 Fixed

    - Shared mixtapes with track covers didn't open
    - Indexing page failed for a logged-in owner
    - Play button in the mixtape overview didn't work

    [Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.8.1...v0.8.2)

---

## 📦 v0.8.1 {#v081}

<span class="md-tag">Release</span>

**🗓️** 2026-11-01

??? note "What changed in v0.8.1"

    ### 🔄 Changed

    - Documentation moved from MkDocs to Zensical, with a new look; the image lightbox, zooming in diagrams and last-changed dates are gone
    - Simplified diagrams that were hard to read
    - Updated dependencies

    ### 🩹 Fixed

    - Help now shows diagrams and its own fonts without internet
    - Diagram on the audio playback overview didn't render
    - Corrected several diagrams and outdated statements in the documentation

    [Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.8.0...v0.8.1)

---

## 📦 v0.8.0 {#v080}

<span class="md-tag">Release</span>

**🗓️** 2026-11-01

!!! warning "Before you upgrade"
    The container now runs as user `1000`, so data written by an older image has to be handed over once, or the app won't start: `sudo chown -R 1000:1000 ./collection-data`. See the [installation guide](../user/creators/installation.md) for named volumes. The example Compose file now reads `PASSWORD` from `docker/.env`. Everyone is logged out once.

??? note "What changed in v0.8.0"

    ### ✨ Added

    - Help is now part of the app: it opens the documentation of the version you run, also without internet
    - Automated tests and code checks on every pull request and before every Docker image
    - Vulnerability scans of the Python packages and the Docker image, and weekly dependency updates by Dependabot
    - Docker health check
    - `SESSION_COOKIE_SECURE` setting for installs that are only reached over HTTPS

    ### 🔄 Changed

    - Docker image is much smaller and runs as a non-root user, read-only in the example Compose file
    - Security headers on every response; requests from other sites that change something are refused
    - Updated packages, including Pillow 13, CairoSVG 2.9.1 and Werkzeug 3.1.9 for security fixes
    - Moved system and cover routes out of `app.py` into their own blueprints
    - New logo and a more pronounced favicon
    - Improved readability of the documentation

    ### 🩹 Fixed

    - Password could be guessed offline from a session cookie: sessions are now signed with a separate random key
    - App now refuses to start in production without a `PASSWORD`
    - Resetting the database left the app working with the old, closed collection
    - Pushing to `master` didn't build a Docker image
    - Documentation build failing on pages that referred to code that wasn't there

    [Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.7.5...v0.8.0)

---

## 📦 v0.7.5 {#v075}

<span class="md-tag">Release</span>

**🗓️** 2026-01-26

??? note "What changed in v0.7.5"

    ### 🔄 Changed

    - Refactored playerControl.js, split across more files
    - Restructuring documentation

    ### 🩹 Fixed

    - Playback stops on mobile
    - Reusing indexing for tracking playback across multiple mixtapes

    [Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.7.4...v0.7.5)

---

## 📦 v0.7.4 {#v074}

<span class="md-tag">Release</span>

**🗓️** 2026-01-25

??? note "What changed in v0.7.4"

    ### 🔄 Changed

    - Removed cover upload limit
    - Added artist to track label for compilation albums
    - Speeded up quering by improving indexes, batching count queries and batching compilcation detection

    ### 🩹 Fixed

    - With new mixtape, every save results in a new one
    - Bottom player play button doesn't resume track after page reload
    - Playback stops on mobile

    [Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.7.3...v0.7.4)

---

## 📦 v0.7.3 {#v073}

<span class="md-tag">Release</span>

**🗓️** 2026-01-24

??? note "What changed in v0.7.3"

    ### ✨ Added

    - Sleep timer

    ### 🩹 Fixed

    - Some Android devices stopped playback when track ended

    [Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.7.2...v0.7.3)

---

## 📦 v0.7.2 {#v072}

<span class="md-tag">Release</span>

**🗓️** 2026-01-23

??? note "What changed in v0.7.2"

    ### ✨ Added

    - Add confirmation modal when emptying mixtape

    ### 🔄 Changed

    - Centralized toast system for better consistency

    ### 🩹 Fixed

    - Chromecasting
    - Android Auto

    [Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.7.1...v0.7.2)

---

## 📦 v0.7.1 {#v071}

<span class="md-tag">Release</span>

**🗓️** 2026-01-22

??? note "What changed in v0.7.1"

    ### ✨ Added

    - Shuffle option for receiver
    - Repeat mode (off/all/one)

    ### 🗑️ Removed

    - Onboarding tooltips (too little under control to be useful)

    [Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.7.0...v0.7.1)

---

## 📦 v0.7.0 {#v070}

<span class="md-tag">Release</span>

**🗓️** 2026-01-21

??? note "What changed in v0.7.0"

    ### ✨ Added

    - Gift receiver experience!
    - Help pages for users
    - Resuming playback on reload

    ### 🩹 Fixed

    - Made playback more resistant against temporary network failures
    - Play button on bottom didn't properly show on mobile devices with a light theme

    [Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.6.0...v0.7.0)

---

## 📦 v0.6.0 {#v060}

<span class="md-tag">Release</span>

**🗓️** 2026-01-19

??? note "What changed in v0.6.0"

    ### ✨ Added

    - Prefetching next song data for improved song switching.

    ### 🩹 Fixed

    - Android car not showing in car.

    [Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.5.9...v0.6.0)

---

## 📦 v0.5.9 {#v059}

<span class="md-tag">Release</span>

**🗓️** 2026-01-17

??? note "What changed in v0.5.9"

    ### 🩹 Fixed

    - Limiter only applied to login page
    - PWA manifest was not dynamic, so would not work for received shared mixtapes

    [Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.5.8...v0.5.9)

---

## 📦 v0.5.8 {#v058}

<span class="md-tag">Release</span>

**🗓️** 2026-01-16

??? note "What changed in v0.5.8"

    ### ✨ Added

    - Added Android Auto support
    - Size-optimized cover generation
    - Mechanical click sound effect for cassette mode
    - Lots of extra and restructured documentation

    ### 🩹 Fixed

    - The artist's album accordions in the search results went missing since v0.5.7

    [Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.5.7...v0.5.8)

---

## 📦 v0.5.7 {#v057}

<span class="md-tag">Release</span>

**🗓️** 2026-01-13

??? note "What changed in v0.5.7"

    ### ✨ Added

    - Added PWA (Progressive Web App) support for offline playback and installation
    - Added ChromeCast support for playback

    ### 🩹 Fixed

    - Allow searching for strange characters in artist/album/track names
    - Type 3 characters to start searching -> 2 characters

    [Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.5.6...v0.5.7)

---

## 📦 v0.5.6 {#v056}

<span class="md-tag">Release</span>

**🗓️** 2026-01-11

??? note "What changed in v0.5.6"

    ### ✨ Added

    - Multi-Architecture Docker Build Setup

    ### 🩹 Fixed

    - Slug sanitation for mixtape titles with spaces and non-URL-safe characters
    - Centered QR code in modal

    [Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.5.5...v0.5.6)

---

## 📦 v0.5.5 {#v055}

<span class="md-tag">Release</span>

**🗓️** 2026-01-09

??? note "What changed in v0.5.5"

    ### ✨ Added

    - Sharing through QR codes on browse, editor and playback pages
    - Filtering and sorting on the mixtape browsing page

    ### 🔄 Changed

    - Changed search bar for the mixtape editor

    [Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.5.4...v0.5.5)

---

## 📦 v0.5.4 {#v054}

<span class="md-tag">Release</span>

**🗓️** 2026-01-07

??? note "What changed in v0.5.4"

    ### 🩹 Fixed

    - Color cassette tape strip

    [Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.5.3...v0.5.4)

---

## 📦 v0.5.3 {#v053}

<span class="md-tag">Release</span>

**🗓️** 2026-01-07

??? note "What changed in v0.5.3"

    ### ✨ Added

    - Immersive walkman mode on mobile

    ### 🩹 Fixed

    - Restored mobile notification pause/play functionality

    [Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.5.2...v0.5.3)

---

## 📦 v0.5.2 {#v052}

<span class="md-tag">Release</span>

**🗓️** 2026-01-06

??? note "What changed in v0.5.2"

    ### ✨ Added

    - Mixtape cover resizing to reduce bandwidth needs
    - Added cassette tape look option to playback

    ### 🔄 Changed

    - Normalize cover images to RGB and handle transparency correctly before saving as JPEG, while slightly adjusting JPEG output settings.

    ### 🩹 Fixed

    - Prevent unnecessary resizing of small cover images

    [Changes since last version](https://github.com/mark-me/mixtape-society/compare/v0.5.1...v0.5.2)

---

## 📦 v0.5.1 {#v051}

<span class="md-tag">Release</span>

**🗓️** 2026-01-04

??? note "What changed in v0.5.1"

    ### ✨ Added

    - Adaptive theming based on the mixtape cover for playback

    [v0.5.1](https://github.com/mark-me/mixtape-society/compare/v0.5.0...v0.5.1)

---

## 📦 v0.5.0 {#v050}

<span class="md-tag">Release</span>

**🗓️** 2026-01-04

??? note "What changed in v0.5.0"

    ### ✨ Added

    - Modal for statistics on the entire collection
    - Improved details in editor for compilation albums
    - Enlarged album cover in album details
    - Hierarchical hints in search results
    - User are alerted on broken DB and can rebuild from UI -> Shared mixtapes still usable while DB is being rebuilt

    ### 🔄 Changed

    - Moved the resync button to the statistics modal
    - Handling of compilation albums is now uniform

    ### 🩹 Fixed

    - Database resync corrupts database
    - Watcher corrupts database when changing lots of files in the music collection
    - Type 2 characters to start searching -> 3 characters
    - Top of search bar focus ring cut-off on top
    - Title of mixtape falls off the screen
    - Navbar on mobile across two rows

    [v0.5.0](https://github.com/mark-me/mixtape-society/compare/v0.4.1...v0.5.0)

---

## 📦 v0.4.1 {#v041}

<span class="md-tag">Release</span>

**🗓️** 2026-01-02

??? note "What changed in v0.4.1"

    ### ✨ Added

    - Fallback cover art
    - Cover art for track search results
    - Cover art in mobile notification

    ### 🔄 Changed

    - CSS changed to sematic color system
    - Cleaning up editor and player javascript

    [v0.4.1](https://github.com/mark-me/mixtape-society/compare/v0.4.0...v0.4.1)

---

## 📦 v0.4.0 {#v040}

<span class="md-tag">Release</span>

**🗓️** 2026-01-01

??? note "What changed in v0.4.0"

    ### ✨ Added

    - Floating buttons in editor for mobile to:
        - Jump to mixtape tracks
        - Save changes
    - Added button for manual resyncing the music collection library

    ### 🩹 Fixed

    - Saving existing mixtapes results in error
    - Covers not available for non-admin users
    - Playback notification on Mobile progress not in sync with actual playback position.

    [v0.4.0](https://github.com/mark-me/mixtape-society/compare/v0.3.0...v0.4.0)

---

## 📦 v0.3.0 {#v030}

<span class="md-tag">Release</span>

**🗓️** 2026-01-01

??? note "What changed in v0.3.0"

    ### ✨ Added

    - Covers included for tracks
    - Composite cover generation
    - Track removal toast

    ### 🔄 Changed

    - Play buttons changed to cover-play buttons

    ### 🩹 Fixed

    - Reordering tracks resulted in track added toast.
    - White theme browsing mixtapes, mixtape title invisible
    - No version information extracted from the repository

    [Changes since previous version](https://github.com/mark-me/mixtape-society/compare/v0.2.5...v0.3.0)

---

## 📦 v0.2.5 {#v025}

<span class="md-tag">Release</span>

**🗓️** 2025-12-30

??? note "What changed in v0.2.5"

    ### ✨ Added

    - Creating cached versions of FLAC's converted to lower (but listenable) quality when creating a mixtape
    - Option to let the user choose higher quality playback

    ### 🔄 Changed

    - Updated documentation

    ### 🩹 Fixed

    - When searching with multiple words, the results narrows down
    - Player control text is illegible in the white theme
    - Editor search result play preview button not in sync with player controls

    [Changes since previous version](https://github.com/mark-me/mixtape-society/compare/v0.2.2...v0.2.5)

---

## 📦 v0.2.2 {#v022}

<span class="md-tag">Release</span>

**🗓️** 2025-12-28

??? note "What changed in v0.2.2"

    ### ✨ Added

    - Possibility to expand the tracks/liner notes for easier reordering and writing notes.
    - Duration of playlist items added

    ### 🔄 Changed

    - Mixtape player page:
        - Playback track layout so it looks better on mobile devices
        - Decreased space for controls on mobile devices
        - More track information in the audio player
    - Mixtape editor page
        - Search results layout in editor looks better on mobile devices
        - Removed redundant labels from artist and album search results
        - Made player in editor consistent with player_mixtape

    ### 🩹 Fixed

    - Track title not rendering on playlist

    [Changes since previous version](https://github.com/mark-me/mixtape-society/compare/v0.2.1...v0.2.2)

---

## 📦 v0.2.1 {#v021}

<span class="md-tag">Release</span>

**🗓️** 2025-12-27

??? note "What changed in v0.2.1"

    ### 🩹 Fixed

    - Mixtapes editing made more uniform and robust against network failures, resulted in fatal crash
    - Fixed album sorting for artists to case insensitive
    - Made cover validation more robust

    [Changes since previous version](https://github.com/mark-me/mixtape-society/compare/v0.2.0...v0.2.1)

---

## 📦 v0.2.0 {#v020}

<span class="md-tag">Release</span>

**🗓️** 2025-12-27

??? note "What changed in v0.2.0"

    ### 🔄 Changed

    - OpenGraph image and added information to better comply with standards [https://opengraph.dev/](https://opengraph.dev/)
    - Changing the title of the mixtape is independent of the filename of the stored mixtape. This ensures keeping the old shared URL alive when changing the title.
    - Navbar to sticky-top

    ### 🩹 Fixed

    - Collapse of the navbar happens only on small screens
    - Better player display on smaller screens
    - Redundant JavaScript removed from editor.html

    [Changes since previous version](https://github.com/mark-me/mixtape-society/compare/v0.1.8-alpha...v0.2.0)

---

## 📦 v0.1.8-alpha {#v018}

<span class="md-tag">Unreleased</span>

**🗓️** 2025-12-26

??? note "What changed in v0.1.8-alpha"

    ### ✨ Added

    - Using tags while searching
        - Artist
        - Album
        - Song
    - Track sorting for albumns by disc and track number
    - Clickable search results so you can change the search to an artist or album
    - Logo in social card cover image
    - Cache pass-1 results between keystrokes, keep the results of Pass 1 (scored rows) around temporarily, so increasing the precision of your search  doesn't need to hit the database again.
    - Added robot.txt to disallow page indexing by search engines

    ### 🔄 Changed

    - Extracted JavaScript from Jinja templates to `static/js`
    - Liner notes before tracks list
    - Remove track icon
    - Removed theme label from navbar
    - Documentation images update
    - Large cover files are scaled down to save bandwidth
    - Sped up searching
    - Better mixtape editing
    - When indexing the music library, Ajax reloading is used to reduce page reloads

    ### 🩹 Fixed

    - Player does not adhere to light/dark theming
    - Possible mixtape collision
    - Loading at first start-up in musiclib
    - Progress report on loading in musiclib

    [Changes since previous version](https://github.com/mark-me/mixtape-society/compare/v0.1.7-alpha...v0.1.8-alpha)

---

## 📦 v0.1.7-alpha {#v017}

<span class="md-tag">Pre-release</span>

**🗓️** 2025-12-18

??? note "What changed in v0.1.7-alpha"

    ### ✨ Added

    - Editing previews - each track in the search-result can be played without adding them to the playlist
    - Project link in navbar

    ### 🔄 Changed

    - Logo and favicon
    - Documentation line-up with app style

    [Changes since previous version](https://github.com/mark-me/mixtape-society/compare/v0.1.6-alpha...v0.1.7-alpha)

---

## 📦 v0.1.6-alpha {#v016}

<span class="md-tag">Pre-release</span>

**🗓️** 2025-12-17

??? note "What changed in v0.1.6-alpha"

    ### 🔄 Changed

    - Extracted CSS to dedicated files in static, and added comments with clear flow

    ### 🩹 Fixed

    - Covers not showing for users that are not logged in
    - Editor headers change according to creating or editing mixtape

    [Changes since previous version](https://github.com/mark-me/mixtape-society/compare/v0.1.5-alpha...v0.1.6-alpha)

---

## 📦 v0.1.5-alpha {#v015}

<span class="md-tag">Pre-release</span>

**🗓️** 2025-12-17

??? note "What changed in v0.1.5-alpha"

    ### ✨ Added

    - Grouping search results:
      - Nesting for Artists: Artists show as top-level headers with summaries (e.g., "2 album(s)", "5 nummer(s)").
      - Albums are nested in an accordion below, each with their own header and collapsible tracks.
      - Folding Tracks: Tracks are hidden by default under a collapsible section (accordion for nested albums, simple collapse for standalone albums). Click the header/button to expand.

    ### 🔄 Changed

    - Moved from JavaScript dialogs to Bootstrap dialogs

    ### 🩹 Fixed

    - Fixed Dockerfile by starting app from factory function

    [Changes since previous version](https://github.com/mark-me/mixtape-society/compare/v0.1.4-alpha...v0.1.5-alpha)

---

## 📦 v0.1.4-alpha {#v014}

<span class="md-tag">Pre-release</span>

**🗓️** 2025-12-16

??? note "What changed in v0.1.4-alpha"

    ### ✨ Added

    - Page that informs user at first startup on the progress of music library scraping

    ### 🔄 Changed

    - Music library extraction backend (Musiclib)
    - Huge overhaul of back-end, making modules less interdependent

    ### 🩹 Fixed

    - Missing standard cover art
    - Theme adherence on some pages
    - Favicon theme adherence
    - Deleting a mixtape actually works

    [Changes since previous version](https://github.com/mark-me/mixtape-society/compare/v0.1.3-alpha...v0.1.4-alpha)

---

## 📦 v0.1.3-alpha {#v013}

<span class="md-tag">Pre-release</span>

**🗓️** 2025-12-15

??? note "What changed in v0.1.3-alpha"

    ### ✨ Added

    - Creating liner notes for a mixtape
    - Pop-up when adding tracks to a mixtape
    - Share mixtape from play page
    - Social card metadata for mixtapes

    ### 🩹 Fixed

    - Moving away from editing a mixtape then returning would lose changes

    [Changes since previous version](https://github.com/mark-me/mixtape-society/compare/v0.1.2-alpha...v0.1.3-alpha)

---

## 📦 v0.1.2-alpha {#v012}

<span class="md-tag">Pre-release</span>

**🗓️** 2025-12-12

??? note "What changed in v0.1.2-alpha"

    ### 🩹 Fixed

    - Made Mixtape browser responsive

    [Changes since previous version](https://github.com/mark-me/mixtape-society/compare/v0.1.1-alpha...v0.1.2-alpha)

---

## 📦 v0.1.1-alpha {#v011}

<span class="md-tag">Pre-release</span>

**🗓️** 2025-12-12

??? note "What changed in v0.1.1-alpha"

    ### ✨ Added

    - Included version information from git tags
    - Docker logging
    - Rate limiting for login

    ### 🔄 Changed

    - Improved music path handling
    - Simplified logging
    - Documentation welcome page

    ### 🩹 Fixed

    - Password handling with strange characters
    - Database locks when too many Watcher related updates

    [Changes since previous version](https://github.com/mark-me/mixtape-society/compare/v0.1.0...v0.1.1-alpha)
