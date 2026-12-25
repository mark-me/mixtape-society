// static/js/embed/player.js

/**
 * The embedded player: plays a mixtape's tracks in order, in a frame on another site.
 * It keeps nothing in the browser and loads nothing but the tracks and the cover.
 */

import { GapFiller } from '../player/gapFiller.js';

const audio = document.getElementById('embed-audio');
const playButton = document.getElementById('embed-play');
const seek = document.getElementById('embed-seek');
const time = document.getElementById('embed-time');
const now = document.getElementById('embed-now');
const tracks = [...document.querySelectorAll('.embed-track')];

let current = -1;
let seeking = false;

// Keeps the sound on between two tracks on a locked Android phone
new GapFiller(audio, () => current + 1 < tracks.length);

function formatTime(seconds) {
    if (!Number.isFinite(seconds)) return '0:00';
    const whole = Math.floor(seconds);
    return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, '0')}`;
}

function showPlaying(playing) {
    playButton.textContent = playing ? '⏸' : '▶';
    playButton.setAttribute('aria-label', playing ? 'Pause' : 'Play');
}

function showTrack() {
    const track = tracks[current];
    if (track) now.textContent = `${track.dataset.title} – ${track.dataset.artist}`;
}

function playFailed(error) {
    // Another track chosen before this one started: not a failure
    if (error?.name === 'AbortError') return;
    console.warn('Play failed:', error);
    // Firefox without a sound card reports an error of its audio output and plays on: a player
    // that isn't paused and has data to play hasn't failed. A track the server refused has none.
    if (!audio.paused && audio.readyState > HTMLMediaElement.HAVE_NOTHING) return;
    now.textContent = "This track can't be played now";
    // Firefox fires play before a track fails to load, and no pause after it
    showPlaying(false);
}

function play(index) {
    if (index < 0 || index >= tracks.length) return;
    current = index;
    const track = tracks[index];
    tracks.forEach((item, i) => item.classList.toggle('active', i === index));
    showTrack();
    audio.src = track.dataset.src;
    audio.play().catch(playFailed);
}

function togglePlay() {
    if (current < 0) {
        play(0);
    } else if (audio.paused) {
        audio.play().catch(playFailed);
    } else {
        audio.pause();
    }
}

playButton.addEventListener('click', togglePlay);
document.getElementById('embed-prev').addEventListener('click', () => play(Math.max(current - 1, 0)));
document.getElementById('embed-next').addEventListener('click', () => play(current + 1));
tracks.forEach((track, index) => track.addEventListener('click', () => {
    if (index === current) togglePlay();
    else play(index);
}));

audio.addEventListener('play', () => showPlaying(true));
// Playing after all, also after a failure was shown
audio.addEventListener('playing', () => {
    showPlaying(true);
    showTrack();
});
audio.addEventListener('pause', () => showPlaying(false));
// On to the next track; after the last one the player stops. The browser fires pause before
// ended, so the play button is back to Play then. An ended that arrives after the listener chose
// another track belongs to the track before: the new one hasn't ended, so it is left alone.
audio.addEventListener('ended', () => {
    if (audio.ended) play(current + 1);
});
// A track the server refuses or that fails to load: the play() promise doesn't always say so
audio.addEventListener('error', () => playFailed(audio.error));

audio.addEventListener('loadedmetadata', () => {
    seek.max = Number.isFinite(audio.duration) ? Math.floor(audio.duration) : 0;
});
audio.addEventListener('timeupdate', () => {
    if (!seeking) seek.value = Math.floor(audio.currentTime);
    time.textContent = formatTime(audio.currentTime);
});
seek.addEventListener('input', () => {
    seeking = true;
    time.textContent = formatTime(Number(seek.value));
});
seek.addEventListener('change', () => {
    seeking = false;
    audio.currentTime = Number(seek.value);
});
