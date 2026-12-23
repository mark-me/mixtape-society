// static/js/browser/randomMixtape.js

// The last pick, so the next one is another, also after the page was left or opened again
const STORAGE_KEY = 'lastRandomMixtape';

/**
 * Picks one of the slugs at random, but not the last pick when there is another.
 * @param {string[]} slugs - The slugs to pick from
 * @param {string|null} last - The last pick
 * @returns {string|undefined} The pick, or undefined when there are no slugs
 */
function pick(slugs, last) {
    const others = slugs.filter(slug => slug !== last);
    const from = others.length ? others : slugs;
    return from[Math.floor(Math.random() * from.length)];
}

/**
 * The Random button: opens the player of one of the mixtapes the search shows, as its Play
 * button does.
 */
export function initRandomMixtape() {
    document.getElementById('randomBtn')?.addEventListener('click', () => {
        const players = new Map();
        document.querySelectorAll('.mixtape-item').forEach(item => {
            // search.js hides the ones whose title doesn't match
            if (item.style.display !== 'none') {
                players.set(item.querySelector('.btn-delete').dataset.slug, item.querySelector('.btn-play').href);
            }
        });

        let last = null;
        try {
            last = localStorage.getItem(STORAGE_KEY);
        } catch {
            // Storage is blocked: the same one can come twice
        }
        const slug = pick([...players.keys()], last);
        if (slug === undefined) return;
        try {
            localStorage.setItem(STORAGE_KEY, slug);
        } catch {
            // As above
        }
        window.location.href = players.get(slug);
    });
}
