// static/js/player/tapeSides.js

/**
 * The two sides of a mixtape, when its maker split it: the template puts the side of each track
 * in data-side. In the cassette view the music stops after side A, until the listener turns the
 * tape over; with AUTO-REVERSE on it plays on. That choice is the listener's, kept in the browser.
 */

const STORAGE_KEY = 'autoReverse';

export class TapeSides {
    /**
     * @param {Iterable<HTMLElement>} trackItems - The tracks in the list, in order
     */
    constructor(trackItems) {
        this.firstOfSideB = [...trackItems].findIndex(track => track.dataset.side === 'B');
    }

    hasSides() {
        return this.firstOfSideB > 0;
    }

    isLastOfSideA(index) {
        return this.hasSides() && index === this.firstOfSideB - 1;
    }
}

export function isAutoReverse() {
    return localStorage.getItem(STORAGE_KEY) === 'on';
}

export function setAutoReverse(on) {
    try {
        localStorage.setItem(STORAGE_KEY, on ? 'on' : 'off');
    } catch (_e) { }
}
