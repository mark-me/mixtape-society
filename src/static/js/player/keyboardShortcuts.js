// static/js/player/keyboardShortcuts.js
// Keyboard shortcuts for the player page. Each one presses the button that
// does the same, so casting, shuffle and repeat behave as with the mouse.

import { isCasting } from './chromecast.js';

const BUTTONS = {
    ' ': 'big-play-btn',
    k: 'big-play-btn',
    ArrowLeft: 'prev-btn-bottom',
    j: 'prev-btn-bottom',
    ArrowRight: 'next-btn-bottom',
    l: 'next-btn-bottom',
    s: 'shuffle-btn-bottom',
    r: 'repeat-btn-bottom',
    t: 'sleep-timer-btn',
};

// Keys that need a track to have started: before that they would start one
const NEED_TRACK = new Set(['ArrowLeft', 'j', 'ArrowRight', 'l']);

/**
 * True when the key belongs to whatever has the focus: typing in a field,
 * Space on a button or link, the arrow keys on the audio element's own controls.
 */
function keyBelongsToFocus(event) {
    const target = event.target;
    if (!(target instanceof Element)) return false;
    if (target.closest('input, textarea, select, [contenteditable=""], [contenteditable="true"]')) {
        return true;
    }
    if (event.key === ' ' && target.closest('button, a, [role="button"], summary')) {
        return true;
    }
    if (target.closest('audio, video')) {
        return true;
    }
    return false;
}

function hasTrack(player) {
    return isCasting() || Boolean(player?.getAttribute('src'));
}

export function handleKeydown(event) {
    if (event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey) return;
    if (keyBelongsToFocus(event)) return;
    // A dialog such as the sleep timer or the share dialog has the keyboard
    if (document.querySelector('.modal.show')) return;

    const key = event.key.length === 1 ? event.key.toLowerCase() : event.key;
    const player = document.getElementById('main-player');

    if (key in BUTTONS) {
        if (event.repeat) return;
        if (NEED_TRACK.has(key) && !hasTrack(player)) return;
        const button = document.getElementById(BUTTONS[key]);
        if (!button || button.disabled) return;
        event.preventDefault();
        button.click();
        return;
    }

    if (key === 'm') {
        if (event.repeat || isCasting() || !player) return;
        event.preventDefault();
        player.muted = !player.muted;
        return;
    }

    if (/^[0-9]$/.test(key)) {
        // 0 is the start of the track, 5 halfway, 9 at 90%
        if (isCasting() || !player || !hasTrack(player)) return;
        if (!Number.isFinite(player.duration) || player.duration <= 0) return;
        event.preventDefault();
        player.currentTime = player.duration * Number(key) / 10;
    }
}

export function initKeyboardShortcuts() {
    document.addEventListener('keydown', handleKeydown);
}
