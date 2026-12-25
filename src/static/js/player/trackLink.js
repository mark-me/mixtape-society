// static/js/player/trackLink.js

/**
 * A link to one track: the share link with #track=3 for the third one. The form is on the list of
 * what stays stable (docs-site/docs/developer/stability.md), as such links are in people's messages.
 */

import { copyText } from '../common/qrShare.js';

/**
 * The place in the list, counted from 0, of the track the page's address names, or -1.
 */
export function linkedTrack(numberOfTracks) {
    const match = /^#track=(\d+)$/.exec(window.location.hash);
    const number = match ? Number(match[1]) : 0;
    return number >= 1 && number <= numberOfTracks ? number - 1 : -1;
}

/**
 * Takes the track out of the address. Once the listener has pressed play, opening the page again
 * goes on where they were, not at that track.
 */
export function forgetLinkedTrack() {
    if (window.location.hash.startsWith('#track=')) {
        history.replaceState(history.state, '', window.location.pathname + window.location.search);
    }
}

/**
 * Makes the button of each track copy the link to it.
 */
export function initTrackLinks(trackItems) {
    trackItems.forEach((item, index) => {
        item.querySelector('.copy-track-link')?.addEventListener('click', () => {
            const page = window.location.origin + window.location.pathname;
            copyText(`${page}#track=${index + 1}`, 'Link to this track copied!', 'Failed to copy link');
        });
    });
}
