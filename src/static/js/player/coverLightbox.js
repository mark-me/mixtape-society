// static/js/player/coverLightbox.js
// A cover in the player opens large: the mixtape's cover at the top, and the cover of the track
// that plays in the player bar. A click on the large cover, the close button or Escape closes it.

export function initCoverLightbox() {
    const modalEl = document.getElementById('coverModal');
    const image = document.getElementById('cover-modal-img');
    const caption = document.getElementById('cover-modal-caption');
    if (!modalEl || !image || !caption) return;

    document.addEventListener('click', (event) => {
        const button = event.target.closest('.cover-zoom-btn');
        const cover = button?.querySelector('img');
        if (!cover?.getAttribute('src')) return;

        image.src = cover.currentSrc || cover.src;
        image.alt = cover.alt;
        caption.textContent = button.dataset.caption || '';
        bootstrap.Modal.getOrCreateInstance(modalEl).show();
    });
}
