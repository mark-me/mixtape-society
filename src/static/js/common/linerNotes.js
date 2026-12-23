// static/js/common/linerNotes.js
// Liner notes as the player shows them, shared by the player and the editor's previews, so the
// two always show the same. marked and DOMPurify are the page's own, from the CDN.

/**
 * Replaces track reference shorthand (#1, #2-4) with the tracks' titles and artists.
 * A backslash before the # keeps it as written: Markdown then shows "\#1" as "#1".
 * A saved track has its title under `track`, as editor/ui.js saves it.
 *
 * @param {string} text - The text containing track references
 * @param {Array} tracks - The mixtape's tracks, in order
 * @returns {string} The text with expanded track references
 */
export function renderTrackReferences(text, tracks) {
    if (typeof text !== 'string') return '';
    if (!Array.isArray(tracks) || tracks.length === 0) return text;

    // Range: #3-7
    text = text.replace(/(\\?)#(\d+)-(\d+)/g, (match, escaped, start, end) => {
        if (escaped) return match;
        start = Number(start);
        end = Number(end);
        if (start > end || start < 1 || end > tracks.length) return match;

        const parts = [];
        for (let i = start; i <= end; i++) {
            const t = tracks[i - 1];
            parts.push(`${i}. ${t.track} — ${t.artist}`);
        }
        return parts.join(' → ');
    });

    // Single: #4
    text = text.replace(/(\\?)#(\d+)/g, (match, escaped, num) => {
        if (escaped) return match;
        const i = Number(num);
        if (i < 1 || i > tracks.length) return match;
        const t = tracks[i - 1];
        return `**${i}. ${t.track} — ${t.artist}**`;
    });

    return text;
}

/**
 * Renders liner notes: track references expanded, then markdown, sanitized.
 *
 * @param {string} notes - The liner notes as written
 * @param {Array} tracks - The mixtape's tracks, in order
 * @returns {string} Safe HTML
 */
export function renderLinerNotes(notes, tracks) {
    const { marked, DOMPurify } = globalThis;
    return DOMPurify.sanitize(marked.parse(renderTrackReferences(notes, tracks)));
}
