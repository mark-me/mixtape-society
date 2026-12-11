// static/js/player/giftLinerNotes.js
// The liner notes on a gift page, shown as the player shows them. The page holds them as plain
// text; this replaces that with the rendered notes. Loaded by templates/_gift_liner_notes.html.

import { renderLinerNotes } from '../common/linerNotes.js';

const data = document.getElementById('gift-liner-notes-data');
const notes = document.getElementById('gift-liner-notes');

if (data && notes && globalThis.marked && globalThis.DOMPurify) {
    try {
        const { notes: markdown, tracks } = JSON.parse(data.textContent);
        notes.innerHTML = renderLinerNotes(markdown, tracks);
        notes.classList.add('rendered');
    } catch (error) {
        // The plain text stays: still the notes, only without their layout
        console.warn('Could not render the liner notes:', error);
    }
}
