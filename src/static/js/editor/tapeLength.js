// static/js/editor/tapeLength.js

/**
 * How long a mixtape is, and whether it fits on a tape. A C60 has 30 minutes a side, a C90 45.
 */

// The tapes to choose from, in minutes. The server knows the same: TAPE_LENGTHS in mixtape_manager.py.
export const TAPE_LENGTHS = [60, 90];

/**
 * "3:45" or "1:02:03" in seconds, or null for a length that isn't known, such as "?:??".
 */
export function secondsOf(duration) {
    if (!/^\d+(:\d{1,2}){1,2}$/.test(duration || '')) return null;
    return duration.split(':').reduce((total, part) => total * 60 + Number(part), 0);
}

/**
 * Seconds as "3:45", or "1:02:03" from an hour on.
 */
export function timeText(seconds) {
    const two = (number) => String(number).padStart(2, '0');
    const minutes = Math.floor(seconds / 60);
    if (minutes < 60) return `${minutes}:${two(seconds % 60)}`;
    return `${Math.floor(minutes / 60)}:${two(minutes % 60)}:${two(seconds % 60)}`;
}

/**
 * The time of these tracks together, and how many have no known length: those don't count.
 */
export function totalOf(tracks) {
    const known = tracks.map(track => secondsOf(track.duration)).filter(seconds => seconds !== null);
    return {
        seconds: known.reduce((total, seconds) => total + seconds, 0),
        unknown: tracks.length - known.length,
    };
}

/**
 * The place of the first of these tracks that doesn't fit on one side of the tape, or -1.
 */
export function firstThatDoesNotFit(tracks, tapeLength) {
    let end = 0;
    return tracks.findIndex(track => {
        end += secondsOf(track.duration) ?? 0;
        return end > tapeLength * 30;  // Half of the minutes, in seconds
    });
}

/**
 * The seconds left on one side with these tracks; below 0 when it is too long.
 */
export function secondsLeft(tracks, tapeLength) {
    return tapeLength * 30 - totalOf(tracks).seconds;
}
