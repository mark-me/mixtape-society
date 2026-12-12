// chromecast.js - Complete Implementation with Queue-Based Track Detection
// =========================================================================

/**
 * Global state
 */
let remotePlayer = null;
let remotePlayerController = null;
let castSession = null;
let lastQueueIndex = -1;
let castTimeUpdateInterval = null;

/**
 * Callbacks that will be set by playerControls.js
 */
let castCallbacks = {
    onCastStart: null,
    onCastEnd: null,
    onTrackChange: null,
    onPlayStateChange: null,
    onTimeUpdate: null,
    onVolumeChange: null
};

/**
 * Current playlist data (stored when casting starts)
 */
let currentPlaylist = [];
let currentCastIndex = 0;

/**
 * Where the cast device was and whether it was paused, as last read while connected:
 * once the session has ended the remote player no longer says
 */
let lastCastState = { time: 0, paused: false };

function rememberCastState() {
    if (!remotePlayer?.isConnected) return;
    lastCastState = { time: remotePlayer.currentTime || 0, paused: !!remotePlayer.isPaused };
}

/**
 * The order the cast queue plays the tracks in: position in the queue → track index.
 * Without shuffle it is 0, 1, 2, …
 */
let castOrder = [];

/**
 * The player's repeat modes ('off', 'all', 'one') as the Cast SDK names them
 */
const castRepeatModes = () => ({
    off: chrome.cast.media.RepeatMode.OFF,
    all: chrome.cast.media.RepeatMode.ALL,
    one: chrome.cast.media.RepeatMode.SINGLE,
});

/**
 * The track index of a queue item: kept in its customData, else taken from where it is in the queue
 */
function trackIndexOfItem(item, position) {
    const index = item?.customData?.trackIndex;
    if (Number.isInteger(index)) return index;
    return castOrder.length > position ? castOrder[position] : position;
}

/**
 * Export: Set callbacks from playerControls.js
 */
export function setCastControlCallbacks(callbacks) {
    castCallbacks = { ...castCallbacks, ...callbacks };
    console.log('✅ Cast callbacks registered:', Object.keys(callbacks));
}

/**
 * Export: Check if currently casting
 */
export function isCasting() {
    return remotePlayer?.isConnected || false;
}

/**
 * Export: Check if cast is playing
 */
export function isCastPlaying() {
    return remotePlayer?.isConnected && !remotePlayer?.isPaused;
}

/**
 * Export: Global casting state (for compatibility)
 */
export let globalCastingState = false;

// =============================================================================
// INITIALIZATION
// =============================================================================

/**
 * Initialize the Cast SDK
 * Call this when your page loads
 */
export function initializeCast() {
    console.log('🎬 Initializing Chromecast...');
    
    // Wait for Cast SDK to load
    window['__onGCastApiAvailable'] = (isAvailable) => {
        if (isAvailable) {
            initializeCastApi();
        } else {
            console.warn('⚠️ Cast SDK not available');
        }
    };
}

/**
 * Initialize Cast API
 */
function initializeCastApi() {
    const castContext = cast.framework.CastContext.getInstance();
    
    // Set options
    castContext.setOptions({
        receiverApplicationId: chrome.cast.media.DEFAULT_MEDIA_RECEIVER_APP_ID,
        autoJoinPolicy: chrome.cast.AutoJoinPolicy.ORIGIN_SCOPED
    });
    
    // Enable debug logging (optional - remove in production)
    castContext.setLoggerLevel(cast.framework.LoggerLevel.INFO);
    
    // Create remote player
    remotePlayer = new cast.framework.RemotePlayer();
    remotePlayerController = new cast.framework.RemotePlayerController(remotePlayer);
    
    // Set up event listeners
    setupCastEventListeners();
    
    console.log('✅ Cast SDK initialized');
    // The page shows its Cast button now: this browser can cast
    document.dispatchEvent(new CustomEvent('cast:ready'));
}

/**
 * Asks the listener which device to cast to. Once connected, playerControls.js loads the
 * mixtape on it (onCastStart), as it does when a session is started from the browser's menu.
 *
 * @returns {Promise<boolean>} Whether a session was started
 */
export async function requestCastSession() {
    try {
        await cast.framework.CastContext.getInstance().requestSession();
        return true;
    } catch (error) {
        // The listener closed the device list, or no device could be reached
        console.warn('⚠️ No cast session:', error);
        return false;
    }
}

/**
 * Whether the cast device already plays something of ours: a session joined again after a
 * reload keeps playing, and isn't loaded again
 */
export function hasCastMedia() {
    const session = cast.framework.CastContext.getInstance().getCurrentSession();
    return Boolean(session?.getMediaSession());
}

/**
 * Set up all Cast event listeners
 */
function setupCastEventListeners() {
    // Connection changes
    remotePlayerController.addEventListener(
        cast.framework.RemotePlayerEventType.IS_CONNECTED_CHANGED,
        handleConnectionChange
    );
    
    // Queue/track changes (METHOD 1 - MAIN EVENT)
    remotePlayerController.addEventListener(
        cast.framework.RemotePlayerEventType.CURRENT_ITEM_CHANGED,
        handleTrackChange
    );
    
    // Media info changes (BACKUP)
    remotePlayerController.addEventListener(
        cast.framework.RemotePlayerEventType.MEDIA_INFO_CHANGED,
        handleMediaInfoChange
    );
    
    // Play/pause state changes
    remotePlayerController.addEventListener(
        cast.framework.RemotePlayerEventType.IS_PAUSED_CHANGED,
        handlePlayStateChange
    );
    
    // Volume changes
    remotePlayerController.addEventListener(
        cast.framework.RemotePlayerEventType.VOLUME_LEVEL_CHANGED,
        handleVolumeChange
    );
    
    remotePlayerController.addEventListener(
        cast.framework.RemotePlayerEventType.IS_MUTED_CHANGED,
        handleVolumeChange
    );
    
    console.log('✅ Cast event listeners registered');
}

// =============================================================================
// EVENT HANDLERS
// =============================================================================

/**
 * Handle connection changes
 */
function handleConnectionChange(e) {
    globalCastingState = e.value;
    
    if (e.value) {
        // Cast connected
        console.log('🚀 Cast session started');
        castSession = cast.framework.CastContext.getInstance().getCurrentSession();
        lastQueueIndex = -1; // Reset
        lastCastState = { time: 0, paused: false };
        
        // Start time updates
        startCastTimeUpdates();
        
        // Call callback
        if (castCallbacks.onCastStart) {
            castCallbacks.onCastStart();
        }
        document.dispatchEvent(new CustomEvent('cast-started'));
    } else {
        // Cast disconnected
        console.log('🛑 Cast session ended');
        castSession = null;
        lastQueueIndex = -1;
        
        // Stop time updates
        stopCastTimeUpdates();
        
        // Call callback, with where the device was, so the page carries on from there
        if (castCallbacks.onCastEnd) {
            castCallbacks.onCastEnd({ ...lastCastState });
        }
        document.dispatchEvent(new CustomEvent('cast-ended'));
    }
}

/**
 * Handle track changes - METHOD 1 (Queue Position)
 * This is the main track detection method
 */
function handleTrackChange() {
    console.log('🔔 CURRENT_ITEM_CHANGED event fired');
    
    if (!remotePlayer?.isConnected) {
        console.log('   ⚠️ Not connected, ignoring');
        return;
    }
    
    if (!castSession) {
        console.log('   ⚠️ No cast session, ignoring');
        return;
    }
    
    const mediaSession = castSession.getMediaSession();
    if (!mediaSession) {
        console.log('   ⚠️ No media session, ignoring');
        return;
    }
    
    const items = mediaSession.items || [];
    const currentItemId = mediaSession.currentItemId;
    
    console.log(`   Current item ID: ${currentItemId}`);
    console.log(`   Total items in queue: ${items.length}`);
    
    // Find the track the current queue item stands for (with shuffle that isn't its place in the queue)
    let trackIndex = -1;
    for (let i = 0; i < items.length; i++) {
        if (items[i].itemId === currentItemId) {
            trackIndex = trackIndexOfItem(items[i], i);
            break;
        }
    }
    
    console.log(`   Calculated track index: ${trackIndex}`);
    console.log(`   Last queue index: ${lastQueueIndex}`);
    
    // Only trigger callback if index actually changed
    if (trackIndex >= 0 && trackIndex !== lastQueueIndex) {
        console.log(`🎵 Track changed from ${lastQueueIndex} to ${trackIndex}`);
        lastQueueIndex = trackIndex;
        currentCastIndex = trackIndex;
        
        // Call callback
        if (castCallbacks.onTrackChange) {
            castCallbacks.onTrackChange(trackIndex);
        }
        // For anyone else who waits for the cast device to move on, such as the sleep timer
        document.dispatchEvent(new CustomEvent('cast-track-changed', { detail: { index: trackIndex } }));
    } else {
        console.log('   ℹ️ Index unchanged, not triggering callback');
    }
}

/**
 * Handle media info changes - BACKUP METHOD
 */
function handleMediaInfoChange() {
    if (!remotePlayer?.isConnected || !remotePlayer.mediaInfo) {
        return;
    }
    
    const mediaInfo = remotePlayer.mediaInfo;
    const metadata = mediaInfo.metadata;
    
    console.log('📻 Media info changed:', {
        title: metadata?.title,
        artist: metadata?.artist,
        album: metadata?.albumName
    });
}

/**
 * Handle play state changes
 */
function handlePlayStateChange() {
    if (!remotePlayer?.isConnected) return;
    
    const isPlaying = !remotePlayer.isPaused;
    console.log(`▶️ Play state changed: ${isPlaying ? 'playing' : 'paused'}`);
    rememberCastState();
    
    if (castCallbacks.onPlayStateChange) {
        castCallbacks.onPlayStateChange(isPlaying);
    }
}

/**
 * Handle volume changes
 */
function handleVolumeChange() {
    if (!remotePlayer?.isConnected) return;
    
    const volume = remotePlayer.volumeLevel;
    const muted = remotePlayer.isMuted;
    
    if (castCallbacks.onVolumeChange) {
        castCallbacks.onVolumeChange(volume, muted);
    }
}

// =============================================================================
// TIME UPDATES (Progress Bar Sync)
// =============================================================================

/**
 * Start polling for time updates
 */
function startCastTimeUpdates() {
    // Clear any existing interval
    stopCastTimeUpdates();
    
    console.log('⏱️ Starting cast time updates');
    
    // Poll every second
    castTimeUpdateInterval = setInterval(() => {
        if (remotePlayer?.isConnected) {
            rememberCastState();
            const currentTime = remotePlayer.currentTime || 0;
            const duration = remotePlayer.duration || 0;
            
            if (castCallbacks.onTimeUpdate) {
                castCallbacks.onTimeUpdate(currentTime, duration);
            }
        }
    }, 1000);
}

/**
 * Stop polling for time updates
 */
function stopCastTimeUpdates() {
    if (castTimeUpdateInterval) {
        clearInterval(castTimeUpdateInterval);
        castTimeUpdateInterval = null;
        console.log('⏹️ Stopped cast time updates');
    }
}

// =============================================================================
// CAST CONTROLS (Export these for playerControls.js to use)
// =============================================================================

/**
 * Play
 */
export function castPlay() {
    console.log('▶️ Cast: Play');
    if (castSession) {
        const mediaSession = castSession.getMediaSession();
        if (mediaSession) {
            mediaSession.play(new chrome.cast.media.PlayRequest());
        }
    }
}

/**
 * Pause
 */
export function castPause() {
    console.log('⏸️ Cast: Pause');
    if (castSession) {
        const mediaSession = castSession.getMediaSession();
        if (mediaSession) {
            mediaSession.pause(new chrome.cast.media.PauseRequest());
        }
    }
}

/**
 * Toggle play/pause
 */
export function castTogglePlayPause() {
    if (remotePlayer?.isPaused) {
        castPlay();
    } else {
        castPause();
    }
}

/**
 * Next track
 */
export function castNext() {
    console.log('⏭️ Cast: Next');
    if (castSession) {
        const mediaSession = castSession.getMediaSession();
        if (mediaSession) {
            mediaSession.queueNext(); // This triggers CURRENT_ITEM_CHANGED event
        }
    }
}

/**
 * Previous track
 */
export function castPrevious() {
    console.log('⏮️ Cast: Previous');
    if (castSession) {
        const mediaSession = castSession.getMediaSession();
        if (mediaSession) {
            mediaSession.queuePrev(); // This triggers CURRENT_ITEM_CHANGED event
        }
    }
}

/**
 * Jump to specific track
 */
export function castJumpToTrack(index) {
    console.log(`🎯 Cast: Jump to track ${index}`);
    
    if (!castSession) {
        console.warn('⚠️ No cast session');
        return;
    }
    
    const mediaSession = castSession.getMediaSession();
    if (!mediaSession) {
        console.warn('⚠️ No media session');
        return;
    }
    
    const items = mediaSession.items || [];
    const item = items.find((candidate, position) => trackIndexOfItem(candidate, position) === index);
    if (!item) {
        console.warn(`⚠️ Track ${index} is not in the cast queue`);
        return;
    }
    
    // Jump to item by ID
    const itemId = item.itemId;
    const jumpRequest = new chrome.cast.media.QueueJumpRequest(itemId);
    mediaSession.queueJump(jumpRequest);
    
    // This will trigger CURRENT_ITEM_CHANGED event automatically
}

// =============================================================================
// START CASTING (Called when user clicks cast button and selects tracks)
// =============================================================================

/**
 * Load and play a playlist on Chromecast
 * 
 * @param {Array} tracks - Array of track objects: [{url, title, artist, album, coverUrl}, ...]
 * @param {number} startIndex - Index to start playing from (default: 0)
 * @param {number} startTime - Seconds into that track to start at (default: 0)
 * @param {Object} options
 * @param {number[]} options.order - Track indices in the order to play them, as shuffle has them (default: as listed)
 * @param {string} options.repeat - The player's repeat mode: 'off', 'all' or 'one' (default: 'off')
 */
export function loadPlaylistAndCast(tracks, startIndex = 0, startTime = 0, { order = null, repeat = 'off' } = {}) {
    console.log(`🎵 Loading ${tracks.length} tracks to Chromecast, starting at ${startIndex}`);
    
    // Store playlist for reference
    currentPlaylist = tracks;
    currentCastIndex = startIndex;
    castOrder = isFullOrder(order, tracks.length) ? [...order] : tracks.map((_, index) => index);
    
    const castSession = cast.framework.CastContext.getInstance().getCurrentSession();
    if (!castSession) {
        console.error('❌ No cast session available');
        return;
    }
    
    // Create queue items, in the order they play
    const queueItems = castOrder.map((index) => {
        const track = tracks[index];
        // Create media info for this track
        const mediaInfo = new chrome.cast.media.MediaInfo(track.url, 'audio/mpeg');
        
        // Set metadata
        mediaInfo.metadata = new chrome.cast.media.MusicTrackMediaMetadata();
        mediaInfo.metadata.title = track.title;
        mediaInfo.metadata.artist = track.artist;
        mediaInfo.metadata.albumName = track.album;
        
        if (track.coverUrl) {
            mediaInfo.metadata.images = [
                new chrome.cast.Image(track.coverUrl)
            ];
        }
        
        // Create queue item
        const queueItem = new chrome.cast.media.QueueItem(mediaInfo);
        // The receiver gives each item its own itemId; customData says which track it is
        queueItem.customData = { trackIndex: index };
        
        return queueItem;
    });
    
    // Carry on where the listener was
    const startPosition = Math.max(castOrder.indexOf(startIndex), 0);
    if (queueItems[startPosition] && startTime > 0) {
        queueItems[startPosition].startTime = startTime;
    }

    // Create queue load request
    const queueLoadRequest = new chrome.cast.media.QueueLoadRequest(queueItems);
    queueLoadRequest.startIndex = startPosition;
    queueLoadRequest.repeatMode = castRepeatModes()[repeat] || chrome.cast.media.RepeatMode.OFF;
    
    // Load the queue
    castSession.loadMedia(queueLoadRequest)
        .then(() => {
            console.log('✅ Playlist loaded to Chromecast');
            lastQueueIndex = startIndex;
        })
        .catch((error) => {
            console.error('❌ Failed to load playlist:', error);
        });
}

function isFullOrder(order, length) {
    return Array.isArray(order) && order.length === length &&
        [...order].sort((a, b) => a - b).every((value, index) => value === index);
}

/**
 * Play the cast queue in a new order (shuffle turned on or off while casting).
 * The track that plays carries on; the queue goes on from it in the new order.
 *
 * @param {number[]} order - Track indices in the order to play them
 */
export function castSetOrder(order) {
    const mediaSession = castSession?.getMediaSession();
    if (!mediaSession || !isFullOrder(order, castOrder.length)) return;

    const items = mediaSession.items || [];
    const itemIds = order.map((index) => {
        const item = items.find((candidate, position) => trackIndexOfItem(candidate, position) === index);
        return item?.itemId;
    });
    if (itemIds.some((itemId) => itemId === undefined)) {
        console.warn('⚠️ Cast queue does not hold every track, not reordering');
        return;
    }

    const request = new chrome.cast.media.QueueReorderItemsRequest(itemIds);
    mediaSession.queueReorderItems(
        request,
        () => { castOrder = [...order]; },
        (error) => console.error('❌ Failed to reorder the cast queue:', error)
    );
}

/**
 * Set the cast queue's repeat mode (repeat changed while casting)
 *
 * @param {string} repeat - The player's repeat mode: 'off', 'all' or 'one'
 */
export function castSetRepeatMode(repeat) {
    const mediaSession = castSession?.getMediaSession();
    const mode = castRepeatModes()[repeat];
    if (!mediaSession || !mode) return;

    mediaSession.queueSetRepeatMode(
        mode,
        () => {},
        (error) => console.error('❌ Failed to set repeat on the cast queue:', error)
    );
}

// =============================================================================
// HELPER: Extract tracks from DOM (for convenience)
// =============================================================================

/**
 * Helper function to extract tracks from your DOM
 * Call this before loadPlaylistAndCast()
 */
export function extractTracksFromDOM() {
    const trackItems = document.querySelectorAll('.track-item');
    const tracks = [];
    
    trackItems.forEach((item) => {
        const track = {
            // The cast device fetches the track itself: it needs the whole address
            url: new URL(item.dataset.path, window.location.href).href,
            title: item.dataset.title,
            artist: item.dataset.artist,
            album: item.dataset.album,
            coverUrl: item.querySelector('.track-cover')?.src || ''
        };
        tracks.push(track);
    });
    
    console.log(`📋 Extracted ${tracks.length} tracks from DOM`);
    return tracks;
}

/**
 * Stop casting and end the session
 */
export function stopCasting() {
    console.log('🛑 Stopping cast session');
    
    const castContext = cast.framework.CastContext.getInstance();
    const session = castContext.getCurrentSession();
    
    if (session) {
        session.endSession(true);
        console.log('✅ Cast session ended');
    } else {
        console.warn('⚠️ No active cast session to stop');
    }
}

// =============================================================================
// AUTO-INITIALIZE
// =============================================================================

// Initialize when script loads
if (typeof cast !== 'undefined') {
    initializeCast();
} else {
    console.log('⏳ Waiting for Cast SDK to load...');
    // The __onGCastApiAvailable callback will handle initialization
}
