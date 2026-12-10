// static/js/pwa/pwa-manager.js
// PWA initialization and offline features management

import { showLegacyToast, showPWAToast } from '../common/toastSystem.js';
import { QualityManager } from '../player/qualityManager.js';

// Tracks downloaded at once for offline play
const DOWNLOADS_AT_ONCE = 3;

/**
 * PWA Manager - Handles service worker registration, installation prompts,
 * and offline functionality controls
 */
class PWAManager {
    constructor() {
        this.swRegistration = null;
        this.deferredPrompt = null;
        this.isOnline = navigator.onLine;
        // What the download button knows: the tracks to keep for offline play, and whether a
        // download is going
        this.offline = { tracks: [], downloading: false };

        this.init();
    }

    /**
     * Initialize PWA features
     */
    async init() {
        // Check for service worker support
        if (!('serviceWorker' in navigator)) {
            console.warn('Service Workers not supported in this browser');
            return;
        }

        // Register service worker
        await this.registerServiceWorker();

        // Setup install prompt handler
        this.setupInstallPrompt();

        // Setup online/offline detection
        this.setupNetworkDetection();

        // Initialize offline controls
        this.initializeOfflineControls();

        // Check for updates periodically
        this.setupUpdateChecks();

        console.log('✅ PWA Manager initialized');
    }

    /**
     * Register the service worker
     */
    async registerServiceWorker() {
        try {
            // The service worker activates as soon as it is installed (skipWaiting in its install
            // step) and takes over the open pages. On a first visit the page works the same with
            // it, so nothing needs to happen. After an update the page keeps running on what it
            // loaded: reloading by itself would stop the music, so the listener chooses when.
            let controlled = Boolean(navigator.serviceWorker.controller);
            navigator.serviceWorker.addEventListener('controllerchange', () => {
                if (controlled) {
                    console.log('🔄 A new version of the app is active');
                    this.showUpdateNotification();
                }
                controlled = true;
            });

            const registration = await navigator.serviceWorker.register('/service-worker.js', {
                scope: '/play/'  // Scope to /play/ only for public mixtapes
            });

            this.swRegistration = registration;

            console.log('✅ Service Worker registered:', registration.scope);

            // Check for updates on page load
            this.checkForUpdate();

        } catch (error) {
            console.error('❌ Service Worker registration failed:', error);
        }
    }

    /**
     * Setup install prompt handling
     */
    setupInstallPrompt() {
        window.addEventListener('beforeinstallprompt', (e) => {
            // Prevent the mini-infobar from appearing on mobile
            e.preventDefault();

            // Store the event for later use
            this.deferredPrompt = e;

            // Show install button
            this.showInstallButton();

            console.log('📱 Install prompt available');
        });

        // Track installation
        window.addEventListener('appinstalled', () => {
            console.log('✅ PWA installed successfully');
            this.deferredPrompt = null;
            this.hideInstallButton();
            this.showToast('App installed successfully!', 'success');
        });
    }

    /**
     * Setup network status detection
     */
    setupNetworkDetection() {
        window.addEventListener('online', () => {
            this.isOnline = true;
            this.refreshOfflineDownload();
            this.updateOfflineIndicator(false);
            this.showToast('Back online', 'success');
            console.log('🌐 Back online');
        });

        window.addEventListener('offline', () => {
            this.isOnline = false;
            this.refreshOfflineDownload();
            this.updateOfflineIndicator(true);
            this.showToast('You are offline', 'warning');
            console.log('📵 Offline');
        });

        // Initial check
        this.updateOfflineIndicator(!this.isOnline);
    }

    /**
     * Show install button in UI
     */
    showInstallButton() {
        const installBtn = document.getElementById('pwa-install-btn');
        if (installBtn) {
            installBtn.style.display = 'block';
            installBtn.addEventListener('click', () => this.promptInstall());
        }
    }

    /**
     * Hide install button
     */
    hideInstallButton() {
        const installBtn = document.getElementById('pwa-install-btn');
        if (installBtn) {
            installBtn.style.display = 'none';
        }
    }

    /**
     * Prompt user to install PWA
     */
    async promptInstall() {
        if (!this.deferredPrompt) {
            console.log('No install prompt available');
            return;
        }

        // Show the install prompt
        this.deferredPrompt.prompt();

        // Wait for user choice
        const { outcome } = await this.deferredPrompt.userChoice;

        console.log(`User ${outcome} the install prompt`);

        // Clear the deferred prompt
        this.deferredPrompt = null;
        this.hideInstallButton();
    }

    /**
     * Update offline indicator in UI
     */
    updateOfflineIndicator(isOffline) {
        const indicator = document.getElementById('offline-indicator');
        if (indicator) {
            indicator.style.display = isOffline ? 'block' : 'none';
        }

        // Add class to body for styling
        document.body.classList.toggle('offline-mode', isOffline);
    }

    /**
     * Show update notification
     */
    showUpdateNotification() {
        if (this.updateNotified) return;
        this.updateNotified = true;
        showPWAToast('A new version of Mixtape Society is ready. Reload the page to use it.', {
            autohide: false,
            actions: [{ label: 'Reload', handler: () => window.location.reload(), primary: true }]
        });
    }

    /**
     * Asks the server for a new version of the service worker. Without a connection, or when
     * the registration changed meanwhile, the check fails; the next one tries again.
     */
    checkForUpdate() {
        this.swRegistration?.update().catch(error => {
            console.warn('Could not check for a new version of the app:', error.message);
        });
    }

    /**
     * Setup periodic update checks
     */
    setupUpdateChecks() {
        // Check for updates every hour
        setInterval(() => {
            if (this.swRegistration) {
                this.checkForUpdate();
            }
        }, 60 * 60 * 1000); // 1 hour
    }

    /**
     * Initialize offline controls (download, cache management)
     */
    initializeOfflineControls() {
        // Download mixtape button
        const downloadMixtapeBtn = document.getElementById('download-mixtape-btn');
        if (downloadMixtapeBtn) {
            downloadMixtapeBtn.addEventListener('click', () => this.downloadMixtapeForOffline());
            // The tracks to download change with the quality the player plays
            document.addEventListener('audio-quality-changed', () => this.refreshOfflineDownload());
            let cassette = document.body.classList.contains('cassette-mode');
            new MutationObserver(() => {
                const now = document.body.classList.contains('cassette-mode');
                if (now !== cassette) {
                    cassette = now;
                    this.refreshOfflineDownload();
                }
            }).observe(document.body, { attributes: true, attributeFilter: ['class'] });
            this.refreshOfflineDownload();
        }

        // Cache management button
        const manageCacheBtn = document.getElementById('manage-cache-btn');
        if (manageCacheBtn) {
            manageCacheBtn.addEventListener('click', () => this.showCacheManagement());
        }

        // Clear cache button
        const clearCacheBtn = document.getElementById('clear-cache-btn');
        if (clearCacheBtn) {
            clearCacheBtn.addEventListener('click', () => this.clearCache());
        }
    }

    /**
     * The slug of the mixtape on this page, or null on another page
     */
    mixtapeSlug() {
        const match = window.location.pathname.match(/^\/play\/share\/([^/]+)$/);
        return match ? decodeURIComponent(match[1]) : null;
    }

    /**
     * Asks the service worker something, and gives its answer
     */
    async askServiceWorker(message) {
        // On a first visit the worker is still installing: wait for it
        const worker = (await navigator.serviceWorker.ready).active;
        if (!worker) {
            throw new Error('Service worker not active');
        }
        return new Promise((resolve, reject) => {
            const channel = new MessageChannel();
            channel.port1.onmessage = (event) => {
                if (event.data.success) {
                    resolve(event.data);
                } else {
                    reject(new Error(event.data.error));
                }
            };
            worker.postMessage(message, [channel.port2]);
        });
    }

    /**
     * The tracks to keep to play this mixtape offline, in the quality the player plays: from
     * the server, which knows their sizes, or, offline, from the page itself
     */
    async offlineTracks(slug) {
        const quality = new QualityManager().getPlaybackQuality();
        if (this.isOnline) {
            const response = await fetch(
                `/play/share/${encodeURIComponent(slug)}/offline.json?quality=${encodeURIComponent(quality)}`,
                { cache: 'no-store' }
            );
            if (!response.ok) {
                throw new Error(`The server answered ${response.status}`);
            }
            return (await response.json()).tracks;
        }
        return Array.from(document.querySelectorAll('.track-item[data-path]'), (item) => ({
            url: `${item.dataset.path}?quality=${encodeURIComponent(quality)}`,
            size: 0,
            ready: true,
        }));
    }

    /**
     * Shows whether this mixtape can be played offline, and what downloading it would take.
     * Asked again when the page opens, so a track the browser dropped to make room is noticed.
     */
    async refreshOfflineDownload() {
        const button = document.getElementById('download-mixtape-btn');
        const slug = this.mixtapeSlug();
        if (!button || !slug || this.offline.downloading) return;
        try {
            const tracks = await this.offlineTracks(slug);
            const { kept } = await this.askServiceWorker({
                action: 'AUDIO_KEPT',
                data: { urls: tracks.map((track) => track.url) },
            });
            const keptUrls = new Set(kept);
            this.offline.tracks = tracks.filter((track) => !keptUrls.has(track.url));
            if (tracks.length === 0) {
                this.showDownloadButton(null);
            } else if (this.offline.tracks.length === 0) {
                this.showDownloadButton('kept');
            } else if (this.isOnline) {
                this.showDownloadButton('download');
            } else {
                this.showDownloadButton(null);
            }
        } catch (error) {
            console.warn('Could not tell whether the mixtape plays offline:', error.message);
            this.showDownloadButton(null);
        }
    }

    /**
     * Sets the download button: 'download' with the size still to download, 'kept' when the
     * whole mixtape plays offline, 'progress' while downloading, or null to hide it
     */
    showDownloadButton(state, done = 0, total = 0) {
        const button = document.getElementById('download-mixtape-btn');
        if (!button) return;
        if (state === null) {
            button.style.display = 'none';
            return;
        }
        const label = {
            download: `Download for offline (${this.formatBytes(this.offline.tracks.reduce((sum, track) => sum + track.size, 0), 0)})`,
            kept: 'Available offline',
            progress: `Downloading ${done} of ${total}…`,
        }[state];
        const icon = {
            download: 'bi-download',
            kept: 'bi-check-circle-fill',
            progress: 'bi-hourglass-split',
        }[state];
        button.replaceChildren();
        const iconEl = document.createElement('i');
        iconEl.className = `bi ${icon} me-2`;
        const text = document.createElement('span');
        text.className = 'btn-text';
        text.textContent = label;
        button.append(iconEl, text);
        button.dataset.state = state;
        button.disabled = state !== 'download';
        button.title = {
            download: 'Download all tracks, so the mixtape plays without a connection',
            kept: 'All tracks are on this device: the mixtape plays without a connection',
            progress: 'Downloading the tracks',
        }[state];
        button.style.display = '';
    }

    /**
     * Downloads the tracks of this mixtape that aren't kept yet, so it plays offline
     */
    async downloadMixtapeForOffline() {
        const tracks = this.offline.tracks;
        if (this.offline.downloading || tracks.length === 0) return;
        this.offline.downloading = true;

        // Ask the browser not to drop what is kept when it runs short of space; it may say no.
        // Not waited for: Firefox asks the listener, and the download goes on meanwhile.
        navigator.storage?.persist?.().catch((error) => {
            console.warn('Could not ask to keep the storage:', error.message);
        });

        let done = 0;
        let notKept = 0;
        let notReady = 0;
        this.showDownloadButton('progress', done, tracks.length);
        for (let i = 0; i < tracks.length; i += DOWNLOADS_AT_ONCE) {
            const batch = tracks.slice(i, i + DOWNLOADS_AT_ONCE);
            const results = await Promise.allSettled(batch.map((track) =>
                this.askServiceWorker({ action: 'CACHE_AUDIO', data: { url: track.url } })
            ));
            results.forEach((result, index) => {
                done++;
                if (result.status === 'rejected' || !result.value.kept) {
                    notKept++;
                    if (!batch[index].ready) notReady++;
                }
            });
            this.showDownloadButton('progress', done, tracks.length);
        }

        this.offline.downloading = false;
        await this.refreshOfflineDownload();
        if (notKept === 0) {
            this.showToast('The mixtape plays offline now', 'success');
        } else if (notReady === notKept) {
            this.showToast(`${notKept} of ${tracks.length} tracks don't have their cassette sound yet. Try again later.`, 'warning');
        } else {
            this.showToast(`${notKept} of ${tracks.length} tracks could not be downloaded. Try again.`, 'warning');
        }
    }

    /**
     * Show cache management modal
     */
    async showCacheManagement() {
        const cacheSize = await this.getCacheSize();

        const modal = new bootstrap.Modal(document.getElementById('cacheManagementModal'));

        // Update UI with cache info
        if (cacheSize) {
            document.getElementById('cache-usage').textContent =
                this.formatBytes(cacheSize.usage);
            document.getElementById('cache-quota').textContent =
                this.formatBytes(cacheSize.quota);
            document.getElementById('cache-percentage').textContent =
                `${cacheSize.percentage}%`;

            // Update progress bar
            const progressBar = document.querySelector('#cache-progress .progress-bar');
            if (progressBar) {
                progressBar.style.width = `${cacheSize.percentage}%`;
                progressBar.textContent = `${cacheSize.percentage}%`;
            }
        }

        modal.show();
    }

    /**
     * Get cache size via service worker
     */
    async getCacheSize() {
        if (!this.swRegistration || !this.swRegistration.active) {
            return null;
        }

        return new Promise((resolve, reject) => {
            const messageChannel = new MessageChannel();

            messageChannel.port1.onmessage = (event) => {
                if (event.data.success) {
                    resolve(event.data.size);
                } else {
                    reject(new Error(event.data.error));
                }
            };

            this.swRegistration.active.postMessage(
                { action: 'GET_CACHE_SIZE' },
                [messageChannel.port2]
            );
        });
    }

    /**
     * Clear cache
     */
    async clearCache(type = 'audio') {
        if (!this.swRegistration || !this.swRegistration.active) {
            this.showToast('Service worker not available', 'danger');
            return;
        }

        const confirmed = confirm(`Clear ${type} cache? This will free up space but you'll need to download tracks again.`);
        if (!confirmed) return;

        return new Promise((resolve, reject) => {
            const messageChannel = new MessageChannel();

            messageChannel.port1.onmessage = (event) => {
                if (event.data.success) {
                    this.showToast('Cache cleared successfully', 'success');
                    resolve();
                } else {
                    this.showToast('Failed to clear cache', 'danger');
                    reject(new Error(event.data.error));
                }
            };

            this.swRegistration.active.postMessage(
                {
                    action: 'CLEAR_CACHE',
                    data: { type }
                },
                [messageChannel.port2]
            );
        });
    }

    /**
     * Show toast notification
     * Uses high-priority PWA toasts for critical events (install, online/offline)
     * Uses regular toasts for informational messages
     */
    showToast(message, type = 'info') {
        // Critical PWA events get high-priority PWA toast (shows immediately, z-index 9999)
        const criticalPWAEvents = ['success', 'warning'];  // Install success, offline warnings
        
        if (criticalPWAEvents.includes(type)) {
            // Use high-priority PWA toast for critical system events
            showPWAToast(message);
        } else {
            // Use regular toast for informational messages
            showLegacyToast(message, type);
        }
    }



    /**
     * Format bytes to human readable string
     */
    formatBytes(bytes, decimals = 2) {
        if (bytes === 0) return '0 Bytes';

        const k = 1024;
        const dm = decimals < 0 ? 0 : decimals;
        const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];

        const i = Math.floor(Math.log(bytes) / Math.log(k));

        return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
    }
}

// Initialize PWA Manager when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        window.pwaManager = new PWAManager();
    });
} else {
    window.pwaManager = new PWAManager();
}

// Export for module use
export default PWAManager;
