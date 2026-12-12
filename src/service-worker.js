// service-worker.js
// Progressive Web App service worker for Mixtape Society
// Provides offline support with smart caching strategies

const CACHE_VERSION = 'v1.0.3';  // Added prefetch support and async caching
const CACHE_NAMES = {
    static: `mixtape-static-${CACHE_VERSION}`,
    audio: `mixtape-audio-${CACHE_VERSION}`,
    images: `mixtape-images-${CACHE_VERSION}`,
    metadata: `mixtape-metadata-${CACHE_VERSION}`,
};

// The app's own files the player page loads (base.html and play_mixtape.html, the modules
// their scripts import, and files the scripts load by path), cached on install so a saved
// mixtape opens offline. One missing module stops the whole player, so
// tests/test_service_worker.py checks that this list is complete.
const STATIC_ASSETS = [
    '/static/css/base.css',
    '/static/css/cassette.css',
    '/static/css/corruptionModals.css',
    '/static/css/play_mixtape.css',
    '/static/audio/cassette-btn.mp3',
    '/static/icons/icon-192.png',
    '/static/images/default_cover.jpg',
    '/static/images/favicon.png',
    '/static/images/logo.png',
    '/static/js/base/collectionStats.js',
    '/static/js/base/databaseCorruption.js',
    '/static/js/base/index.js',
    '/static/js/base/themeSwitcher.js',
    '/static/js/common/linerNotes.js',
    '/static/js/common/qrShare.js',
    '/static/js/common/toastSystem.js',
    '/static/js/player/adaptiveTheming.js',
    '/static/js/player/androidAuto.js',
    '/static/js/player/autoAdvanceManager.js',
    '/static/js/player/cassettePlayer.js',
    '/static/js/player/chromecast.js',
    '/static/js/player/coverLightbox.js',
    '/static/js/player/crossfadeManager.js',
    '/static/js/player/index.js',
    '/static/js/player/linerNotes.js',
    '/static/js/player/mixtapeData.js',
    '/static/js/player/playbackManager.js',
    '/static/js/player/playerControls.js',
    '/static/js/player/playerUtils.js',
    '/static/js/player/qualityManager.js',
    '/static/js/player/queueManager.js',
    '/static/js/player/sleepTimer.js',
    '/static/js/player/keyboardShortcuts.js',
    '/static/js/player/stateManager.js',
    '/static/js/player/uiSyncManager.js',
    '/static/js/player/wakeLockManager.js',
    '/static/js/pwa/pwa-manager.js',
];

// External CDN resources the player page loads. These must be the exact URLs in base.html and
// play_mixtape.html: the page asks for them by URL, so any other version is never served from cache.
const CDN_HOST = 'cdn.jsdelivr.net';
const CDN_ASSETS = [
    'https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css',
    'https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js',
    'https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css',
    'https://cdn.jsdelivr.net/npm/easymde@2.21.0/dist/easymde.min.css',
    'https://cdn.jsdelivr.net/npm/marked@15.0.12/marked.min.js',
    'https://cdn.jsdelivr.net/npm/dompurify@3.5.1/dist/purify.min.js',
    'https://cdn.jsdelivr.net/npm/node-vibrant@3.2.1-alpha.1/dist/vibrant.min.js',
];

// ======================
// Installation
// ======================

self.addEventListener('install', (event) => {
    console.log('[SW] Installing service worker...');

    event.waitUntil(
        Promise.all([
            // Cache the app's files and the CDN libraries. A failure here fails the install,
            // so the worker never activates without what a saved player page needs offline
            // (such as DOMPurify for the liner notes); the browser tries the update again later.
            caches.open(CACHE_NAMES.static).then((cache) => {
                console.log('[SW] Caching static assets');
                return cache.addAll(STATIC_ASSETS);
            }),
            caches.open(CACHE_NAMES.static).then((cache) => {
                console.log('[SW] Caching CDN assets');
                return cache.addAll(CDN_ASSETS);
            })
        ]).then(() => {
            console.log('[SW] Installation complete');
            // Immediately activate this worker
            return self.skipWaiting();
        })
    );
});

// ======================
// Activation
// ======================

self.addEventListener('activate', (event) => {
    console.log('[SW] Activating service worker...');

    event.waitUntil(
        Promise.all([
            // Clean up old caches
            caches.keys().then((cacheNames) => {
                const validCacheNames = Object.values(CACHE_NAMES);
                return Promise.all(
                    cacheNames.map((cacheName) => {
                        if (!validCacheNames.includes(cacheName)) {
                            console.log('[SW] Deleting old cache:', cacheName);
                            return caches.delete(cacheName);
                        }
                    })
                );
            }),
            forgetPagesKeptAsImages(),
            // Take control of all clients immediately
            self.clients.claim()
        ]).then(() => {
            console.log('[SW] Activation complete');
        })
    );
});

/**
 * Earlier versions kept the gift pages and the admin cache stats in the images cache, and
 * answered them from there for good: those copies go, so an old one isn't shown offline.
 */
async function forgetPagesKeptAsImages() {
    const cache = await caches.open(CACHE_NAMES.images);
    const requests = await cache.keys();
    await Promise.all(requests
        .filter((request) => !new URL(request.url).pathname.startsWith('/play/covers/'))
        .map((request) => cache.delete(request)));
}

function isGiftPage(pathname) {
    return pathname.startsWith('/play/gift-playful/') || pathname.startsWith('/play/gift-elegant/');
}

// ======================
// Fetch Strategy
// ======================

self.addEventListener('fetch', (event) => {
    const { request } = event;
    const url = new URL(request.url);

    // Skip non-GET requests
    if (request.method !== 'GET') {
        return;
    }

    // Skip chrome-extension and other non-http(s) requests
    if (!url.protocol.startsWith('http')) {
        return;
    }

    // CDN libraries are requested by /play/ pages but live on another host, so they are
    // routed before the /play/ path check below, which would otherwise send them to the network
    if (url.hostname === CDN_HOST) {
        event.respondWith(handleCDNResource(request));
        return;
    }

    // The app's own files, which /play/ pages load from /static/
    if (url.origin === self.location.origin && url.pathname.startsWith('/static/')) {
        event.respondWith(handleAppAsset(request));
        return;
    }

    // ONLY handle /play/ routes - ignore everything else
    if (!url.pathname.startsWith('/play/')) {
        return;
    }

    if (url.pathname === '/play/' || url.pathname === '/play') {
        // Redirect to last visited mixtape or show message
        event.respondWith(handleRootPlay(request));
        return;
    }

    // Route to appropriate strategy for /play/ routes only
    // FIXED: Check for specific patterns in correct order

    // 1. Mixtape share and gift pages (HTML pages): from the server while it can be reached,
    // so an edit or a withdrawn link shows
    if (url.pathname.startsWith('/play/share/') || isGiftPage(url.pathname)) {
        event.respondWith(handleMixtapePage(request));
    }
    // 2. Cover images
    else if (url.pathname.startsWith('/play/covers/')) {
        event.respondWith(handleStaticAsset(request));
    }
    // 3. Audio files with caching support
    // Audio paths look like: /play/Artist/Album/Track.mp3
    else if (isAudioFile(url.pathname)) {
        if (request.headers.has('Range')) {
            // The player asks for parts of a track as it plays and seeks; the whole track is
            // kept in the background, once, so it plays offline next time
            event.waitUntil(keepAudioInBackground(request.url));
            // A part of a track that is not kept is left to the browser, which asks the server for
            // it: the server answers ranges itself, and a request the player breaks off when it
            // seeks or skips is then no error in the service worker. Until the worker knows what
            // it keeps (just after it starts), or when offline, it answers, from the cache if it can.
            if (audioKept.loaded && !audioKept.urls.has(request.url) && self.navigator.onLine !== false) {
                return;
            }
        }
        event.respondWith(handleAudioRequest(request));
    }
    // 4. Anything else, such as the admin cache stats, is left to the server
});

/**
 * Determines if a URL pathname is an audio file
 */
function isAudioFile(pathname) {
    const audioExtensions = ['.mp3', '.m4a', '.flac', '.ogg', '.aac', '.wav', '.opus'];
    const lowerPath = pathname.toLowerCase();
    return audioExtensions.some(ext => lowerPath.endsWith(ext));
}

// Add this new handler:
async function handleRootPlay(request) {
    // Try to get last visited mixtape from IndexedDB or localStorage
    // For now, return a helpful page
    const html = `
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Mixtape Society</title>
            <style>
                body {
                    font-family: system-ui, sans-serif;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    min-height: 100vh;
                    margin: 0;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    text-align: center;
                    padding: 20px;
                }
                .container { max-width: 500px; }
                h1 { font-size: 2.5rem; margin: 0 0 1rem; }
                p { font-size: 1.1rem; opacity: 0.9; line-height: 1.6; }
                a {
                    display: inline-block;
                    background: white;
                    color: #667eea;
                    padding: 12px 24px;
                    border-radius: 8px;
                    text-decoration: none;
                    font-weight: 600;
                    margin-top: 1rem;
                }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🎵 Mixtape Society</h1>
                <p>This app needs a specific mixtape link to play.</p>
                <p>Open your mixtape share link to start listening!</p>
                <a href="/" onclick="if(navigator.serviceWorker.controller){navigator.serviceWorker.controller.postMessage({action:'SKIP_WAITING'});}">Go to Main Site</a>
            </div>
        </body>
        </html>
    `;

    return new Response(html, {
        status: 200,
        headers: { 'Content-Type': 'text/html' }
    });
}

// ======================
// Strategy Implementations
// ======================

/**
 * Handles audio file requests with proper Range request support
 *
 * Strategy:
 * 1. For Range requests: from the cache if the track is kept, otherwise the network
 * 2. For full requests: Cache-first with network fallback
 * 3. Always cache full (200) responses for offline support
 *
 * Range requests are critical for audio seeking and must be handled correctly.
 */
/**
 * Whether a response may be kept: not when the server says no-store, as it does when it plays a
 * stand-in until the cassette sound of a track is made.
 */
function isCacheable(response) {
    return response.ok && response.status === 200 && !(response.headers.get('Cache-Control') || '').includes('no-store');
}

/**
 * The tracks in the audio cache, by URL, so the fetch handler can tell at once (it cannot wait
 * for the cache) whether to answer a request or leave it to the browser. Read from the cache
 * when the worker starts, and kept up to date as tracks are kept and dropped.
 */
const audioKept = { loaded: false, urls: new Set() };
const audioKeptReady = caches.open(CACHE_NAMES.audio)
    .then((cache) => cache.keys())
    .then((requests) => requests.forEach((r) => audioKept.urls.add(r.url)))
    .catch((err) => console.warn('[SW] ⚠️ Could not list the kept audio:', err))
    .finally(() => { audioKept.loaded = true; });

async function keepAudio(cache, url, response) {
    await cache.put(url, response);
    audioKept.urls.add(url);
}

// Downloads in progress, so each track is fetched once however many parts the player asks for,
// and tracks the server would not let be kept (a stand-in while the cassette sound is made),
// which are not asked for again for a minute
const audioDownloads = new Map();
const audioNotKeptUntil = new Map();

/**
 * Keeps the whole of a track in the audio cache, unless it is there or on its way: then it
 * waits for the download already going.
 */
async function keepAudioInBackground(url) {
    await audioKeptReady;
    if (audioDownloads.has(url)) {
        return audioDownloads.get(url);
    }
    if (audioKept.urls.has(url) || (audioNotKeptUntil.get(url) || 0) > Date.now()) {
        return;
    }
    const download = (async () => {
        try {
            const response = await fetch(url, { credentials: 'include' });
            if (!isCacheable(response)) {
                audioNotKeptUntil.set(url, Date.now() + 60_000);
                return;
            }
            await keepAudio(await caches.open(CACHE_NAMES.audio), url, response);
            console.log('[SW] ✅ Kept audio for offline play');
        } catch (err) {
            console.warn('[SW] ⚠️ Could not keep audio:', err.message);
        } finally {
            audioDownloads.delete(url);
        }
    })();
    audioDownloads.set(url, download);
    return download;
}

async function handleAudioRequest(request) {
    const url = new URL(request.url);
    const cacheKey = url.toString(); // Full URL including query params
    const isRangeRequest = request.headers.has('Range');
    const isHeadRequest = request.method === 'HEAD';

    console.log('[SW] Audio request:', {
        method: request.method,
        path: url.pathname.split('/').pop(),
        quality: url.searchParams.get('quality'),
        isRange: isRangeRequest
    });

    // Each promise in here is awaited before it is returned: one returned as it is would fail past
    // the catch below, and the browser would then report an unexpected error in the service
    // worker. It does when reading a file is cut off, as when the player skips or seeks.
    try {
        const cache = await caches.open(CACHE_NAMES.audio);

        // Try to get full file from cache (we only cache 200 responses, not 206)
        const cachedResponse = await cache.match(cacheKey);

        // A stand-in kept by an earlier version of this worker is dropped, so the real file comes
        if (cachedResponse && !isCacheable(cachedResponse)) {
            await cache.delete(cacheKey);
            audioKept.urls.delete(cacheKey);
        } else if (cachedResponse) {
            console.log('[SW] 📦 Found cached audio file');

            // For HEAD requests, just return headers
            if (isHeadRequest) {
                return new Response(null, {
                    status: 200,
                    headers: cachedResponse.headers
                });
            }

            // If this is a range request, we need to slice the cached response
            if (isRangeRequest) {
                return await createRangeResponse(cachedResponse, request.headers.get('Range'));
            }

            // For non-range requests, return the full cached file
            return cachedResponse;
        }

        // Not in cache - fetch from network
        console.log('[SW] 🌐 Fetching from network...');

        // For HEAD requests, just check if file exists
        if (isHeadRequest) {
            const headResponse = await fetch(request);
            return headResponse;
        }

        // A part of a track: the server answers it; the whole track is kept in the background
        // (see the fetch handler)
        if (isRangeRequest) {
            return await fetch(request);
        }

        // For non-range requests, just fetch and cache
        const response = await fetch(request);

        if (isCacheable(response)) {
            // Cache asynchronously (don't block response)
            keepAudio(cache, cacheKey, response.clone()).catch(err => {
                console.warn('[SW] ⚠️ Failed to cache audio:', err);
            });
            console.log('[SW] ✅ Cached audio file (async)');
        }

        return response;

    } catch (error) {
        console.error('[SW] Audio request error:', error.message);

        // Final fallback: try direct network request
        try {
            return await fetch(request);
        } catch (fallbackError) {
            return new Response('Audio unavailable', {
                status: 503,
                statusText: 'Service Unavailable'
            });
        }
    }
}

/**
 * Creates a 206 Partial Content response from a full cached response
 * This allows serving range requests from cached full files
 */
async function createRangeResponse(fullResponse, rangeHeader) {
    const fullResponseClone = fullResponse.clone();
    const arrayBuffer = await fullResponseClone.arrayBuffer();
    const fullLength = arrayBuffer.byteLength;

    // Parse range header: "bytes=0-1023" or "bytes=1024-"
    const rangeMatch = rangeHeader.match(/bytes=(\d+)-(\d*)/);
    if (!rangeMatch) {
        // Invalid range header, return full response
        return fullResponse;
    }

    const start = parseInt(rangeMatch[1], 10);
    const end = rangeMatch[2] ? parseInt(rangeMatch[2], 10) : fullLength - 1;

    // Validate range
    if (start >= fullLength || end >= fullLength || start > end) {
        return new Response('Range Not Satisfiable', {
            status: 416,
            headers: {
                'Content-Range': `bytes */${fullLength}`
            }
        });
    }

    // Slice the requested range
    const rangeBuffer = arrayBuffer.slice(start, end + 1);
    const rangeLength = rangeBuffer.byteLength;

    // Create 206 Partial Content response
    const headers = new Headers(fullResponse.headers);
    headers.set('Content-Length', rangeLength.toString());
    headers.set('Content-Range', `bytes ${start}-${end}/${fullLength}`);
    headers.set('Accept-Ranges', 'bytes');

    return new Response(rangeBuffer, {
        status: 206,
        statusText: 'Partial Content',
        headers: headers
    });
}

/**
 * Handles the app's own files under /static/
 * Strategy: Network first, so a new release of the app is used as soon as it is online,
 * with the cached copy (from the install or an earlier visit) when the network fails.
 */
async function handleAppAsset(request) {
    const cache = await caches.open(CACHE_NAMES.static);
    const range = request.headers.get('Range');

    try {
        const response = await fetch(request);
        // A 206 holds only part of the file, so only whole responses are kept
        if (response.status === 200) {
            cache.put(request, response.clone());
        }
        return response;
    } catch (error) {
        const cachedResponse = await cache.match(request);
        if (cachedResponse) {
            // The cassette button sound may be asked for in ranges by the audio element
            return range ? createRangeResponse(cachedResponse, range) : cachedResponse;
        }
        console.error('[SW] App asset not available offline:', request.url);
        return new Response('Offline: Resource not available', { status: 503 });
    }
}

/**
 * Handles cover images
 * Strategy: Cache first, fallback to network
 */
async function handleStaticAsset(request) {
    try {
        const cache = await caches.open(CACHE_NAMES.images);
        const cachedResponse = await cache.match(request);

        if (cachedResponse) {
            return cachedResponse;
        }

        // Not in cache - fetch from network
        const response = await fetch(request);

        if (response.ok) {
            // Cache for next time
            cache.put(request, response.clone());
        }

        return response;
    } catch (error) {
        console.error('[SW] Static asset fetch failed:', error);

        // Try to find in any cache as last resort
        const response = await caches.match(request);
        if (response) {
            return response;
        }

        // Return placeholder for images
        if (request.destination === 'image') {
            return new Response(
                '<svg xmlns="http://www.w3.org/2000/svg" width="200" height="200"><rect fill="#ddd" width="200" height="200"/><text x="50%" y="50%" text-anchor="middle" fill="#999">Offline</text></svg>',
                { headers: { 'Content-Type': 'image/svg+xml' } }
            );
        }

        return new Response('Offline', { status: 503 });
    }
}

/**
 * Handles mixtape page requests
 * Strategy: Network first with cache fallback
 */
async function handleMixtapePage(request) {
    try {
        // Try network first
        const response = await fetch(request);

        const cache = await caches.open(CACHE_NAMES.metadata);
        if (response.ok) {
            // Cache successful response
            cache.put(request, response.clone());
        } else if (response.status === 410) {
            // The owner no longer shares this mixtape: the copy kept for offline goes too
            await cache.delete(request);
        }

        return response;
    } catch (error) {
        console.log('[SW] Network failed, trying cache:', request.url);

        // Network failed - try cache
        const cachedResponse = await caches.match(request);
        if (cachedResponse) {
            // Add offline indicator header
            const headers = new Headers(cachedResponse.headers);
            headers.set('X-Offline-Mode', 'true');

            return new Response(cachedResponse.body, {
                status: cachedResponse.status,
                statusText: cachedResponse.statusText,
                headers
            });
        }

        // No cache available - return offline page
        return getOfflinePage();
    }
}

/**
 * Handles CDN resources
 * Strategy: Cache first
 */
async function handleCDNResource(request) {
    const cache = await caches.open(CACHE_NAMES.static);
    const cachedResponse = await cache.match(request);

    if (cachedResponse) {
        return cachedResponse;
    }

    try {
        const response = await fetch(request);

        if (response.ok) {
            cache.put(request, response.clone());
        }

        return response;
    } catch (error) {
        console.error('[SW] CDN fetch failed:', error);
        return new Response('Offline: Resource not available', { status: 503 });
    }
}

/**
 * Returns a basic offline page
 */
function getOfflinePage() {
    const html = `
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Offline - Mixtape Society</title>
            <style>
                body {
                    font-family: system-ui, -apple-system, sans-serif;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    min-height: 100vh;
                    margin: 0;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    text-align: center;
                    padding: 20px;
                }
                .offline-container {
                    max-width: 500px;
                }
                h1 { font-size: 3rem; margin: 0 0 1rem; }
                p { font-size: 1.2rem; opacity: 0.9; }
                button {
                    background: white;
                    color: #667eea;
                    border: none;
                    padding: 12px 24px;
                    border-radius: 8px;
                    font-size: 1rem;
                    font-weight: 600;
                    cursor: pointer;
                    margin-top: 1rem;
                }
                button:hover { opacity: 0.9; }
            </style>
        </head>
        <body>
            <div class="offline-container">
                <h1>📻</h1>
                <h2>You're Offline</h2>
                <p>This page isn't available offline yet. Check your connection and try again.</p>
                <button onclick="window.location.reload()">Try Again</button>
            </div>
        </body>
        </html>
    `;

    return new Response(html, {
        status: 503,
        headers: { 'Content-Type': 'text/html' }
    });
}

// ======================
// Background Sync (for future use)
// ======================

self.addEventListener('sync', (event) => {
    if (event.tag === 'sync-mixtapes') {
        event.waitUntil(syncMixtapes());
    }
});

async function syncMixtapes() {
    // Placeholder for future sync functionality
    console.log('[SW] Background sync triggered');
}

// ======================
// Message Handler (for cache management)
// ======================

self.addEventListener('message', (event) => {
    const { action, data } = event.data;

    switch (action) {
        case 'SKIP_WAITING':
            self.skipWaiting();
            break;

        case 'CACHE_AUDIO':
            // A track to keep for offline play, by the address the player asks for it
            keepAudioInBackground(new URL(data.url, self.location.origin).href)
                .then(() => {
                    const kept = audioKept.urls.has(new URL(data.url, self.location.origin).href);
                    event.ports[0].postMessage({ success: true, kept });
                })
                .catch(err => {
                    event.ports[0].postMessage({ success: false, error: err.message });
                });
            break;

        case 'AUDIO_KEPT':
            // Which of these tracks are kept, checked in the cache itself: a browser short of
            // space may have dropped some
            audioKeptOf(data.urls)
                .then(kept => {
                    event.ports[0].postMessage({ success: true, kept });
                })
                .catch(err => {
                    event.ports[0].postMessage({ success: false, error: err.message });
                });
            break;

        case 'CLEAR_CACHE':
            clearCaches(data.type)
                .then(() => {
                    event.ports[0].postMessage({ success: true });
                })
                .catch(err => {
                    event.ports[0].postMessage({ success: false, error: err.message });
                });
            break;

        case 'GET_CACHE_SIZE':
            getCacheSize()
                .then(size => {
                    event.ports[0].postMessage({ success: true, size });
                })
                .catch(err => {
                    event.ports[0].postMessage({ success: false, error: err.message });
                });
            break;
    }
});

/**
 * The addresses among these whose track is in the audio cache.
 */
async function audioKeptOf(urls) {
    await audioKeptReady;
    const cache = await caches.open(CACHE_NAMES.audio);
    const kept = [];
    for (const url of urls) {
        const href = new URL(url, self.location.origin).href;
        if (await cache.match(href)) {
            kept.push(url);
            audioKept.urls.add(href);
        } else {
            audioKept.urls.delete(href);
        }
    }
    return kept;
}

/**
 * Clear specific cache type or all caches
 */
async function clearCaches(type) {
    if (type === 'all') {
        const cacheNames = Object.values(CACHE_NAMES);
        await Promise.all(cacheNames.map(name => caches.delete(name)));
        audioKept.urls.clear();
        console.log('[SW] Cleared all caches');
    } else if (CACHE_NAMES[type]) {
        await caches.delete(CACHE_NAMES[type]);
        if (type === 'audio') {
            audioKept.urls.clear();
        }
        console.log(`[SW] Cleared ${type} cache`);
    }
}

/**
 * Calculate total cache size
 */
async function getCacheSize() {
    if (!navigator.storage || !navigator.storage.estimate) {
        return null;
    }

    const estimate = await navigator.storage.estimate();
    return {
        usage: estimate.usage,
        quota: estimate.quota,
        percentage: ((estimate.usage / estimate.quota) * 100).toFixed(2)
    };
}
