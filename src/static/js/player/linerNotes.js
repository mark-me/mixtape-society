// static/js/player/linerNotes.js
import { renderLinerNotes } from '../common/linerNotes.js';

/**
 * Toggles chevron icon rotation based on collapse state
 */
function setupChevronToggle(headerBtn) {
    if (!headerBtn) return;

    headerBtn.addEventListener('click', function () {
        const icon = this.querySelector('.transition-chevron');
        if (!icon) return;

        const isExpanded = this.getAttribute('aria-expanded') === 'true';
        icon.classList.toggle('rotated', isExpanded);
    });
}

/**
 * Initializes liner notes rendering and collapse functionality
 */
export function initLinerNotes() {
    const linerNotesEl = document.getElementById('rendered-liner-notes');
    if (!linerNotesEl) return;

    // Get data from global variables (injected by Jinja)
    const rawMarkdown = window.__mixtapeData?.rawMarkdown ?? '';
    const tracks = window.__mixtapeData?.tracks ?? [];

    // Render function
    const render = () => {
        linerNotesEl.innerHTML = renderLinerNotes(rawMarkdown, tracks);
    }

    // Initial render
    render();

    // Re-render whenever the collapse is shown
    const collapseEl = document.getElementById('linerNotesCollapse');
    collapseEl?.addEventListener('shown.bs.collapse', render);

    // Setup chevron rotation
    const headerBtn = document.querySelector('[data-bs-target="#linerNotesCollapse"]');
    setupChevronToggle(headerBtn);
}
