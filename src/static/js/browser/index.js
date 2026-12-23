// static/js/browser/index.js
import { initDeleteMixtape } from './deleteMixtape.js';
import { initCopyMixtape } from './copyMixtape.js';
import { initRandomMixtape } from './randomMixtape.js';
import { initQRShare } from '../common/qrShare.js';
import { initSorting } from './sorting.js';
import { initSearch } from './search.js';

document.addEventListener('DOMContentLoaded', () => {
    initDeleteMixtape();
    initCopyMixtape();
    initRandomMixtape();
    initSorting();
    initSearch();

    // Initialize QR sharing for browser page
    initQRShare({
        shareButtonSelector: '.qr-share-btn',
        modalId: 'qrShareModal',
        getSlug: (button) => button ? button.dataset.slug : null,
        autoShow: true
    });
});
