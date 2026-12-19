---
icon: lucide/archive
---

# Backup & Export

Your mixtapes are yours. Take them all with you in one file, bring them back when you need to, and play any mixtape in another player.

---

## 💾 Download a Backup {#backup}

On **My Mixtapes**, open the **Backup** menu and choose **Download backup**. You get one `.zip` file, named after today's date, with:

- every mixtape: its title, tracks, liner notes and whether it is shared
- the cover of each mixtape
- your gift preferences: the **From** name and the unwrap style a new gift starts with

Your music is **not** in the backup: a mixtape only says which tracks it plays, as their place in your music library. That keeps the file small, and it is why a backup can be restored on another server with the same library.

!!! tip "Keep it somewhere else"
    A backup on the same disk as the app does not help when that disk fails. Keep a copy on another device or in your usual backup.

---

## ♻️ Restore a Backup {#restore}

On **My Mixtapes**, open the **Backup** menu, choose **Restore backup…**, pick the `.zip` and press **Restore**. Afterwards a message shows what happened:

- **Restored**: the mixtapes that were added
- **Already here**: mixtapes with the same link as one on this server were left as they are. Restoring never overwrites a mixtape, so it is always safe to try.
- **Could not be read**: files in the backup that are not a mixtape, or are damaged, were left out. The rest is restored.
- **Not in this server's music library**: tracks of a restored mixtape that this server does not have (see below)

Your gift preferences come back only if you have not changed them on this server yet.

---

## 🚚 Moving to Another Server {#moving}

A backup holds no web address, so you can restore it on a server with another address: new share links and QR codes get the new address by themselves. Keep in mind:

- **Links you already sent go to the old address.** Share links in messages and printed QR codes keep working only if the new server takes over the old address.
- **The music library needs the same folders.** A track is found by its place in the library, such as `Artist/Album/01 Track.flac`. The library itself may be in another place on the new server. After restoring, the message lists every track it could not find; a track that is missing still shows in the mixtape, but does not play.
- **The password and other settings** come from the server's own configuration, not from the backup.

Covers of albums and the prepared audio versions are made again on the new server as they are needed.

---

## 🎶 Play a Mixtape in Another Player {#m3u}

Each mixtape on **My Mixtapes** has a purple **playlist** button (♫). It downloads the mixtape as an `.m3u8` playlist that players such as **VLC**, **mpv** or **foobar2000** open.

Each track in the playlist is a link to the app, so it plays on any device that can reach your server, just as the player does. Your listeners find the same playlist on the mixtape's page, under the buttons, so they can listen in their own player too.

!!! note
    The playlist streams from your server: it does not play when the server cannot be reached. To listen offline, use **Download for offline** in the player.
