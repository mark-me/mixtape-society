// static/js/common/jCard.js

/**
 * The J-card tab of the share dialog: a PDF of the paper inlay of a cassette case.
 * Only the owner has the tab.
 */

import { showLegacyToast } from './toastSystem.js';

// What the owner should know before printing, by the names in the X-J-Card-Notices header
const NOTICES = {
    tracks: "Not all tracks fit on the card. The list ends with how many are left out.",
    notes: "The liner notes don't fit on the card and are cut off.",
    characters: "Some characters can't be printed and are left out, such as emoji.",
};

/**
 * Says whether the card's code works: it doesn't while the mixtape isn't shared.
 */
export function showCardSharing(shared) {
    const warning = document.getElementById('j-card-not-shared');
    if (warning) warning.hidden = shared;
}

/**
 * Sets up the tab.
 *
 * @param {Function} getSlug - Gives the slug of the mixtape the dialog is open for
 * @param {Function} getSender - Gives the owner's name as saved for gifts, if any
 */
export function setupJCardTab(getSlug, getSender) {
    const form = document.getElementById('j-card-form');
    if (!form) return;
    const from = document.getElementById('j-card-from');
    const notices = document.getElementById('j-card-notices');

    document.getElementById('j-card-share-tab').addEventListener('show.bs.tab', () => {
        if (!from.value) from.value = getSender() || '';
        notices.replaceChildren();
    });
    // The dialog may open for another mixtape, and for someone else, the next time
    form.closest('.modal').addEventListener('hidden.bs.modal', () => form.reset());

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const slug = getSlug();
        const button = document.getElementById('j-card-download');
        button.disabled = true;
        notices.replaceChildren();
        try {
            const response = await fetch(`/j-card/${encodeURIComponent(slug)}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    to: document.getElementById('j-card-to').value,
                    from: from.value,
                    notes: document.getElementById('j-card-with-notes').checked,
                    paper: document.getElementById('j-card-paper').value,
                }),
            });
            // Someone logged out in the meantime gets the login page, not a PDF
            if (!response.ok || response.headers.get('Content-Type') !== 'application/pdf') {
                throw new Error(`HTTP ${response.status}`);
            }
            save(await response.blob(), `${slug}-j-card.pdf`);
            notices.replaceChildren(...(response.headers.get('X-J-Card-Notices') || '')
                .split(' ').filter(name => NOTICES[name]).map(name => {
                    const line = document.createElement('p');
                    line.className = 'alert alert-warning py-2 px-3 small mb-2';
                    line.textContent = NOTICES[name];
                    return line;
                }));
        } catch (error) {
            console.error('Making the J-card failed:', error);
            showLegacyToast('Failed to make the J-card', 'danger');
        } finally {
            button.disabled = false;
        }
    });
}

function save(blob, filename) {
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(link.href);
}
