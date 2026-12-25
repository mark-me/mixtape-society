---
icon: lucide/pencil
---

![Mixtape editor](../../images/recorder.png){ align=right width="90" }

# The Mixtape Editor

How to put a mixtape together: find tracks, put them in order, and give the mixtape a cover, liner notes and a title.

![The editor, with search results on the left and the mixtape on the right](../images/screenshot/editing.png)

## 🆕 Start a mixtape {#start}

On **My Mixtapes**, click **New**. To change a mixtape you made earlier, click its **Edit** button.

### Copy a mixtape {#copy}

A copy is a quick start for a variant, for example with a few other tracks for someone else. It also gives the same mixtape a second link, which you can stop sharing on its own.

1. On **My Mixtapes**, click the **Copy** button of the mixtape.
2. Type a title for the copy. Its [link](sharing.md#link) is made from this title and stays the same.
3. Click **Copy and edit**. The copy opens in the editor.

The copy has the same tracks with your notes on them, the same cover and the same liner notes. From then on the two are separate: changing, sharing or deleting one doesn't touch the other. The copy isn't shared until you [share it](sharing.md#withdraw).

## 🔍 Find and add tracks {#search}

Type at least two letters in **Search library...**. The results show artists, albums and tracks that match, with the matching letters marked. The search finds words by how they start: `lo` finds *Love* and *Lovely*, not *Glove*. Accents don't count: `beyonce` finds *Beyoncé*.

- The green plus button next to a track adds it to the end of the mixtape.
- Open an album and click **Add whole album** to add all its tracks.
- The play button next to a track plays it, so you can listen before you add it.

### Recently added {#recent}

Until you search, the library shows the 50 tracks added most recently, newest first. Added goes by the date of the file, so a track whose tags you edit counts as new too. Clear the search field to see the list again.

### Search in one kind {#search-kind}

To search in one kind only, put a tag before the word. The ⓘ button next to the search field lists them:

| Search | Finds |
| ------ | ----- |
| `artist:beatles` | Artists only |
| `album:abbey` | Albums only |
| `track:hey` | Tracks only |
| `artist:radiohead album:ok` | Both at once |

## 🔀 Order the tracks {#tracks}

The **Tracks** tab lists the mixtape in order. Drag a track to move it. The expand button next to the tabs makes the list larger, which helps with a long mixtape.

- The bin button on a track removes it.
- **Empty mixtape** removes all tracks.

### Side A and side B {#sides}

Split the mixtape into two sides, as a cassette has: end side A on a strong song, and open side B with another mood.

1. Click **Split into side A and side B** under the tracks. A line **Side B** appears halfway.
2. Drag the line to where side B should start, or drag tracks across it.

Each side has at least one track. The ✕ on the line takes the sides away again; the tracks stay. A track you add goes to the end of side B. If removing or moving tracks leaves a side empty, the sides go too.

The player shows **Side A** and **Side B** above the tracks. In [cassette mode](../recipients/player.md#cassette) the music stops after side A, until the listener turns the tape over.

### Choose a tape length {#tape-length}

Above the tracks stands the total time of the mixtape. Under **Tape** you can choose a cassette to fill:

| Tape | Time |
| ---- | ---- |
| **No limit** | As long as you like; every mixtape starts with this |
| **C60** | 30 minutes a side |
| **C90** | 45 minutes a side |

With a tape chosen, the editor shows the time left on each side, or by how much a side is too long. Tracks marked **Doesn't fit** run past the end of their side. Remove some or move them to the other side; you can also leave them and save the mixtape as it is.

A tape has two sides. If the mixtape has none yet and is too long for side A, side B starts at the first track that doesn't fit. You can move the line after that. The ✕ to take the sides away is back when you choose **No limit**.

A track without a known length doesn't count, and the editor says how many there are. Only you see the tape length; the player doesn't show it.

### Write a note on a track {#track-notes}

Click **Add a note** under a track's title to write why the song is on the tape, in at most 280 characters. Press Enter when you are done, and click the note to change it. Empty the field to remove it.

The player shows the note while that track plays. The listener doesn't see beforehand which tracks have one. It is plain text, so Markdown stays as you typed it. The note moves with the track, and goes when you remove the track.

Notes don't show in the player you [put on a website](sharing.md#embed), or on the screen of a Chromecast.

## 🖼️ Choose a cover {#cover}

Without a cover of your own, every page shows the app's default cover, a cassette with Mixtape Society on it. The button on the cover gives two choices:

- **Upload Image**: a JPG, PNG, GIF or WebP image of at most 32 MB. The app makes it at most 1200 pixels wide.
- **Generate Composite**: a grid of the album covers of the tracks in the mixtape.

## 📝 Write liner notes {#liner-notes}

The **Liner Notes** tab is for what you want the listener to know: why you chose these songs, or what they go with. Write in Markdown, or use the toolbar for bold, lists and links. **Preview** shows the notes as the player will.

Refer to tracks by their number:

- `#3` shows as the third track's title and artist, in bold.
- `#2-4` shows tracks 2 to 4, one after the other.

A number that the mixtape doesn't have stays as you typed it. The references follow the order of the tracks, so moving a track changes what `#3` shows. To write `#3` itself, put a backslash before it: `\#3`.

### Add background from Wikipedia {#background}

The editor can look up an artist, album or track on Wikipedia for you. This is off until you turn it on: set `WIKIPEDIA_LANGUAGE` in the [settings](installation.md#settings) to the language you want, such as `en` or `nl`, and start the app again.

1. In the **Liner Notes** tab, click the **W** button on the toolbar.
2. Pick an artist, album or track of the mixtape and click **Look up**.
3. Choose the right article. Click its title to read it on Wikipedia first.
4. Click **Add to notes**. The first paragraph goes into your notes below the cursor's line, with a link to the article.

The text is now yours to shorten or change. Leave the line with the source in place: Wikipedia's license asks for it.

When you click **Look up**, your server sends the names of that artist, album or track to Wikipedia, which also sees your server's internet address and that Mixtape Society asks. Nothing goes out at any other time. Listeners see your notes only, and their browser loads nothing from Wikipedia unless they click the link.

## 💾 Give it a title and save {#save}

Type the title in **Name your mixtape...** and click **Save**. A mixtape needs at least one track; one without a title is saved as "Unnamed Mixtape".

The first save also makes the mixtape's link, from its title. Changing the title later doesn't change the link. See [Sharing Mixtapes](sharing.md#link).

After saving, the **Share** button appears next to **Save**. Changes you make later reach listeners as soon as you save them.
