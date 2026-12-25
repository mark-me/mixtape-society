// static/js/editor/playlist.js
import { escapeHtml, showConfirm } from "./utils.js";
import { TAPE_LENGTHS, firstThatDoesNotFit, secondsLeft, timeText, totalOf } from "./tapeLength.js";

const { Sortable } = window;

// The longest note on a track. The server refuses a longer one: MAX_NOTE_LENGTH in routes/editor.py.
const MAX_NOTE_LENGTH = 280;

export let playlist = [];
// Where side B starts: the place in the playlist of its first track, or null without sides
export let sideB = null;
// The minutes on the tape the maker chose, or null for no limit
export let tapeLength = null;
const playlistOl = document.getElementById("playlist");
const playlistCount = document.getElementById("playlist-count");

/* -----------------------------------------------------------------
 *  Unsaved-changes callbacks
 *
 *  UI code (ui.js) will register functions that should be called
 *  whenever the playlist is mutated (add, clear, remove, reorder).
 *  This decouples the playlist module from the UI and avoids a
 *  circular import.
 * -----------------------------------------------------------------*/
let unsavedCallback = () => {};
let trackRemovedCallback = () => {};
let trackAddedCallback = () => {};

export function registerUnsavedCallback(cb) {
    if (typeof cb === "function") unsavedCallback = cb;
}

export function registerTrackRemovedCallback(cb) {
    if (typeof cb === "function") trackRemovedCallback = cb;
}

export function registerTrackAddedCallback(cb) {
    if (typeof cb === "function") trackAddedCallback = cb;
}

export function setPlaylist(newTracks) {
    playlist.length = 0;
    newTracks.forEach(t => playlist.push(t));
}

/**
 * Starts side B at this place. Each side has at least one track: with any other place, or none,
 * the mixtape has no sides.
 */
export function setSideB(index) {
    sideB = Number.isInteger(index) && index > 0 && index < playlist.length ? index : null;
}

/**
 * Chooses a tape; anything but the length of one is no limit.
 */
export function setTapeLength(minutes) {
    tapeLength = TAPE_LENGTHS.includes(minutes) ? minutes : null;
}

/**
 * Splits a mixtape without sides that is too long for side A of its tape: side B starts at the
 * first track that doesn't fit, and at the second one at the earliest.
 */
function splitWhereSideAIsFull() {
    if (!tapeLength || sideB !== null) return;
    const first = firstThatDoesNotFit(playlist, tapeLength);
    if (first >= 0) setSideB(Math.max(first, 1));
}

/**
 * Initializes the playlist UI and event handlers for user interaction.
 */
export function initPlaylist() {
    renderPlaylist();
    attachPlaylistEvents();
    setupAudioPlayerListeners();
}

/**
 * Adds a track item to the playlist if it is not already present.
 * Prevents duplicate tracks and updates the playlist display after addition.
 */
export function addToPlaylist(item) {
    // Safety net: if the item comes from a direct search result,
    // it might have a "tracks" array instead of being a flat track.
    if (item.tracks && Array.isArray(item.tracks) && item.tracks.length > 0) {
        const sub = item.tracks[0];
        item = {
            artist: item.raw_artist || item.artist || '',
            album: item.raw_album || item.album || '',
            track: sub.track || '',
            duration: sub.duration || '',
            path: sub.path || '',
            filename: sub.filename || '',
            cover: item.cover || '',
        };
    }

    // Normalization: guarantee the exact structure we need
    const normalized = {
        artist: item.artist || '',
        album: item.album || '',
        track: item.track || '',
        duration: item.duration || '',
        path: item.path || '',
        filename: item.filename || '',
        cover: item.cover || ''
    };

    // Duplicate check using the normalized fields
    const exists = playlist.some(t => t.path === item.path);
    if (exists) return;

    // Add to playlist and refresh UI
    playlist.push(normalized);
    splitWhereSideAIsFull();
    renderPlaylist();

    trackAddedCallback();
    unsavedCallback();
}

/**
 * Attaches event handlers for clearing and reordering the playlist in the UI.
 */
function attachPlaylistEvents() {
    document.getElementById("clear-playlist")
        .addEventListener("click", async () => {
            if (playlist.length === 0) return;

            const confirmed = await showConfirm({
                title: "Empty Mixtape",
                message: `Are you sure you want to remove all ${playlist.length} track${playlist.length !== 1 ? 's' : ''} from this mixtape?`,
                confirmText: "Empty Mixtape",
                cancelText: "Cancel"
            });

            if (confirmed) {
                playlist.length = 0;
                setSideB(null);
                renderPlaylist();
                unsavedCallback();
            }
        });

    document.getElementById("tape-length").addEventListener("change", (e) => {
        setTapeLength(Number(e.target.value));
        splitWhereSideAIsFull();
        renderPlaylist();
        unsavedCallback();
    });

    // Where side A of the tape is full. Without a tape halfway, as the cassette view does for a
    // mixtape without sides. From there it can be dragged
    document.getElementById("split-sides").addEventListener("click", () => {
        splitWhereSideAIsFull();
        if (sideB === null) setSideB(Math.ceil(playlist.length / 2));
        renderPlaylist();
        playlistOl.querySelector('.side-divider')?.scrollIntoView({ block: 'nearest' });
        unsavedCallback();
    });

    // Sortable.js integration
    Sortable.create(playlistOl, {
        animation: 150,
        handle: '.drag-handle',
        onEnd: ({ item }) => {
            // Rebuild playlist array from DOM order
            const rows = [...playlistOl.children];
            const divider = rows.findIndex(li => li.classList.contains('side-divider'));
            const newOrder = rows
                .filter(li => !li.classList.contains('side-divider'))
                .map(li => playlist[li.dataset.index]);
            if (item.classList.contains('side-divider') && (divider < 1 || divider >= newOrder.length)) {
                // The line itself can't go before the first track or after the last: it goes back
                renderPlaylist();
                return;
            }
            playlist.length = 0;
            newOrder.forEach(t => playlist.push(t));
            setSideB(divider);

            renderPlaylist();
            unsavedCallback();
        }
    });
}

/**
 * Sets up audio player event listeners to sync play/pause button states
 */
function setupAudioPlayerListeners() {
    const player = document.getElementById('global-audio-player');
    if (!player) return;

    player.addEventListener('play', updatePlayPauseButtons);
    player.addEventListener('pause', updatePlayPauseButtons);
    player.addEventListener('ended', updatePlayPauseButtons);
}

/**
 * Updates all play/pause button states based on current playback
 */
function updatePlayPauseButtons() {
    const player = document.getElementById('global-audio-player');
    const isPlaying = player && !player.paused;

    document.querySelectorAll('.play-overlay-btn').forEach(btn => {
        const icon = btn.querySelector('i');
        if (!icon) return;

        const trackPath = btn.dataset.path;
        const currentSrc = player.src;

        // Check if this button's track is currently playing
        const isThisTrackPlaying = currentSrc && currentSrc.includes(trackPath);

        if (isThisTrackPlaying && isPlaying) {
            // This track is playing - show pause icon
            icon.classList.remove('bi-play-fill', 'bi-ban');
            icon.classList.add('bi-pause-fill');
        } else {
            // This track is not playing or paused - show play icon
            icon.classList.remove('bi-pause-fill', 'bi-ban');
            icon.classList.add(trackPath ? 'bi-play-fill' : 'bi-ban');
        }
    });
}

/**
 * Helper function to safely escape values for HTML rendering
 */
function esc(value) {
    if (value == null) return "";
    if (typeof value === "number") return String(value);
    return escapeHtml(String(value));
}

/**
 * Lets the owner write a note on one track. The note is kept on the track itself, so it moves and
 * goes with it. The list isn't rendered again while typing, or the text field would lose the cursor.
 */
function attachNoteEvents(li) {
    const track = playlist[li.dataset.index];
    const button = li.querySelector('.note-btn');
    const editor = li.querySelector('.note-editor');
    const field = editor.querySelector('textarea');

    const show = () => {
        button.querySelector('.note-text').textContent = track.note || 'Add a note';
        button.classList.toggle('has-note', Boolean(track.note));
        editor.querySelector('.note-count').textContent = `${field.value.length} / ${MAX_NOTE_LENGTH}`;
    };
    const open = (opened) => {
        editor.hidden = !opened;
        button.setAttribute('aria-expanded', String(opened));
        (opened ? field : button).focus();
    };

    button.addEventListener('click', () => open(editor.hidden));
    field.addEventListener('input', () => {
        track.note = field.value.trim();
        show();
        unsavedCallback();
    });
    field.addEventListener('keydown', (e) => {
        // A note is one line: Enter is done with it, as Escape is. Not while an input method
        // uses Enter to choose a character.
        if ((e.key === 'Enter' && !e.isComposing) || e.key === 'Escape') {
            e.preventDefault();
            open(false);
        }
    });
    show();
}

// The line between the last track of side A and the first of side B, dragged as a track is
const SIDE_DIVIDER = `
        <li class="side-divider d-flex align-items-center rounded px-3 py-2 mb-2">
            <div class="drag-handle me-3">⋮⋮</div>
            <strong class="flex-grow-1">Side B</strong>
            <button type="button" class="btn btn-sm btn-outline-secondary join-sides"
                    title="Remove the sides" aria-label="Remove the sides">
                <i class="bi bi-x-lg" aria-hidden="true"></i>
            </button>
        </li>`;

/**
 * The sides of the tape, each with its name, where it starts in the playlist, and its tracks.
 * A mixtape without sides is all on side A.
 */
function tapeSides() {
    const start = sideB ?? playlist.length;
    return [
        { name: 'Side A', start: 0, tracks: playlist.slice(0, start) },
        { name: 'Side B', start, tracks: playlist.slice(start) },
    ];
}

/**
 * The places in the playlist of the tracks that don't fit on their side of the tape.
 */
function tracksThatDoNotFit() {
    const places = new Set();
    if (!tapeLength) return places;
    for (const { start, tracks } of tapeSides()) {
        const first = firstThatDoesNotFit(tracks, tapeLength);
        if (first < 0) continue;
        for (let i = first; i < tracks.length; i++) places.add(start + i);
    }
    return places;
}

/**
 * Shows the time of the mixtape, and with a tape chosen what is left on each side.
 */
function renderTapeTime() {
    const { seconds, unknown } = totalOf(playlist);
    document.getElementById("tape-length").value = tapeLength ?? '';
    document.getElementById("total-time").textContent = timeText(seconds);

    const note = document.getElementById("unknown-lengths");
    note.hidden = unknown === 0;
    note.textContent = unknown === 1
        ? "1 track has no known length and doesn't count."
        : `${unknown} tracks have no known length and don't count.`;

    const sides = document.getElementById("time-left");
    sides.hidden = !tapeLength;
    sides.replaceChildren(...(tapeLength ? tapeSides() : []).map(({ name, tracks }) => {
        const left = secondsLeft(tracks, tapeLength);
        const side = document.createElement('span');
        side.className = `me-3 ${left < 0 ? 'text-danger fw-bold' : 'text-muted'}`;
        side.textContent = `${name}: ${timeText(Math.abs(left))} ${left < 0 ? 'too long' : 'left'}`;
        return side;
    }));
}

/**
 * Renders the current playlist in the UI and attaches event handlers for playback and removal.
 */
export function renderPlaylist() {
    const tooLong = tracksThatDoNotFit();
    playlistOl.innerHTML = playlist.map((item, idx) => `${idx === sideB ? SIDE_DIVIDER : ''}
        <li class="rounded p-3 mb-2 shadow-sm playlist-item bg-body-tertiary border${tooLong.has(idx) ? ' does-not-fit' : ''}"
            data-index="${esc(idx)}">

            <div class="d-flex align-items-center">
                <div class="drag-handle me-3 text-muted">⋮⋮</div>

                <!-- Cover wrapper -->
                <div class="track-cover-wrapper me-3">
                    ${item.cover
                        ? `<img src="/${esc(item.cover)}" alt="Cover" class="track-cover">`
                        : `<div class="track-cover-placeholder"></div>`
                    }
                    <button class="btn play-overlay-btn"
                            data-path="${esc(encodeURIComponent(item.path || ""))}"
                            ${item.path ? "" : 'disabled'}>
                        <i class="bi bi-play-fill"></i>
                    </button>
                </div>

                <!-- Text content -->
                <div class="flex-grow-1 min-w-0 me-3">
                    <strong class="text-truncate">${esc(item.track)}</strong>
                    <small class="text-muted text-truncate">${esc(item.artist)} • ${esc(item.album)}</small>
                    ${tooLong.has(idx) ? `<small class="text-danger">Doesn't fit</small>` : ''}
                    <button type="button" class="note-btn text-truncate" aria-expanded="false"
                            aria-controls="track-note-${esc(idx)}">
                        <i class="bi bi-chat-quote me-1" aria-hidden="true"></i><span class="note-text"></span>
                    </button>
                </div>

                <!-- Duration -->
                <span class="text-muted me-3 flex-shrink-0" style="min-width: 50px; text-align: right;">
                    ${esc(item.duration) || "?:??"}
                </span>

                <!-- Delete button -->
                <button class="btn btn-danger btn-sm flex-shrink-0 remove-btn" data-index="${esc(idx)}">
                    <i class="bi bi-trash-fill"></i>
                </button>
            </div>

            <!-- The note on this track: opened with the button under its title -->
            <div class="note-editor mt-2" id="track-note-${esc(idx)}" hidden>
                <textarea class="form-control form-control-sm" rows="3" maxlength="${MAX_NOTE_LENGTH}"
                          placeholder="Why is this song on the tape?"
                          aria-label="Note on ${esc(item.track)}">${esc(item.note)}</textarea>
                <small class="note-count text-muted"></small>
            </div>
        </li>
    `).join("");

    playlistCount.textContent = `(${playlist.length})`;
    document.getElementById("split-sides").hidden = sideB !== null || playlist.length < 2;
    renderTapeTime();
    const joinSides = playlistOl.querySelector('.join-sides');
    // A tape has two sides: they can go once there is no tape chosen
    if (joinSides) joinSides.hidden = tapeLength !== null;
    joinSides?.addEventListener('click', () => {
        setSideB(null);
        renderPlaylist();
        unsavedCallback();
    });

    // Attach play/pause button handlers
    document.querySelectorAll('.play-overlay-btn').forEach(btn => {
        btn.onclick = function (e) {
            e.stopPropagation();

            const {path} = this.dataset;
            if (!path) return;

            const player = document.getElementById('global-audio-player');
            const container = document.getElementById('audio-player-container');
            const playlistItem = this.closest('.playlist-item');
            const icon = this.querySelector('i');

            // Get current source
            const currentSrc = player.src ? player.src.split('/').pop() : '';
            const isThisTrack = currentSrc === path;

            // Remove 'playing' class from all items
            document.querySelectorAll('.playlist-item.playing').forEach(el => {
                el.classList.remove('playing');
                const btnIcon = el.querySelector('.play-overlay-btn i');
                if (btnIcon) {
                    btnIcon.classList.replace('bi-pause-fill', 'bi-play-fill');
                }
            });

            if (isThisTrack) {
                // Same track clicked
                if (player.paused) {
                    // Was paused → resume
                    player.play().catch(err => console.error("Resume failed:", err));
                    playlistItem.classList.add('playing');
                    icon.classList.replace('bi-play-fill', 'bi-pause-fill');
                } else {
                    // Was playing → pause
                    player.pause();
                    playlistItem.classList.remove('playing');
                    icon.classList.replace('bi-pause-fill', 'bi-play-fill');
                }
            } else {
                // Different track → load and play
                player.src = `/play/${path}`;
                player.play().catch(err => console.error("Play failed:", err));
                container.style.display = 'block';

                // Mark as playing
                playlistItem.classList.add('playing');
                icon.classList.replace('bi-play-fill', 'bi-pause-fill');

                // Update now-playing info
                const item = playlist[playlistItem.dataset.index];
                document.getElementById('now-playing-title').textContent = item.track;
                document.getElementById('now-playing-artist').textContent = `${item.artist} • ${item.album}`;

                // Update player cover
                const playerCover = document.getElementById('now-playing-cover');
                if (item.cover) {
                    playerCover.src = `/${item.cover}`;
                    playerCover.style.display = 'block';
                } else {
                    playerCover.style.display = 'none';
                }
            }
        };
    });

    // Attach delete button handlers
    document.querySelectorAll('.remove-btn').forEach(btn => {
        btn.onclick = () => {
            const index = Number(btn.dataset.index);
            playlist.splice(index, 1);
            if (sideB !== null) setSideB(index < sideB ? sideB - 1 : sideB);
            renderPlaylist();
            trackRemovedCallback();
            unsavedCallback();
        };
    });

    playlistOl.querySelectorAll('.playlist-item').forEach(attachNoteEvents);

    // Update play/pause button states after rendering
    updatePlayPauseButtons();
}
