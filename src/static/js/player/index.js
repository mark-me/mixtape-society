// static/js/player/index.js
import "./mixtapeData.js";  // First: sets window.__mixtapeData for the others
import { initPlayerControls } from './playerControls.js';
import { initLinerNotes } from './linerNotes.js';
import { initAdaptiveTheming } from './adaptiveTheming.js';
import { initCassettePlayer } from './cassettePlayer.js';
import { initQRShare } from '../common/qrShare.js';
import { initializeCast, loadPlaylistAndCast, extractTracksFromDOM, stopCasting } from './chromecast.js';
import { initSleepTimer } from './sleepTimer.js';
import { initKeyboardShortcuts } from './keyboardShortcuts.js';
import { initCoverLightbox } from './coverLightbox.js';

document.addEventListener('DOMContentLoaded', () => {
    // Initialize adaptive theming first (before other UI elements render)
    initAdaptiveTheming();

    // Initialize each independent module
    initPlayerControls();
    initLinerNotes();

    // Initialize cassette player (retro mode)
    initCassettePlayer();

    // Initialize sleep timer
    initSleepTimer();

    // Keyboard shortcuts: space, arrows, J/K/L, M, S, R, T and 0-9
    initKeyboardShortcuts();

    // A click on a cover shows it large
    initCoverLightbox();

    // Initialize QR share for player page
    // Share button is the big play button companion
    initQRShare({
        shareButtonSelector: '#big-share-btn',
        modalId: 'qrShareModal',
        getSlug: () => {
            // Extract slug from URL: /share/mixtape-slug
            const match = window.location.pathname.match(/\/share\/([^\/]+)/);
            return match ? match[1] : null;
        },
        autoShow: true  // Always visible on play page
    });

    // Initialize Chromecast
    initializeCast();

    document.addEventListener('cast:ready', () => {
        const castBtn = document.getElementById('cast-button');
        if (castBtn) {
            castBtn.hidden = false;
            castBtn.addEventListener('click', () => {
                if (castBtn.classList.contains('connected')) {
                    stopCasting();  // Stop if already casting
                } else {
                    // Start casting with tracks from DOM
                    const tracks = extractTracksFromDOM();
                    loadPlaylistAndCast(tracks, 0);
                }
            });
        }
    });
});
