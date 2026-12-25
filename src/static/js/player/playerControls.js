// static/js/player/playerControls.js
// REFACTORED VERSION 3.0 - Modular architecture

import {
    globalCastingState,
    isCasting,
    castPlay,
    castPause,
    castTogglePlayPause,
    castNext,
    castPrevious,
    castJumpToTrack,
    isCastPlaying,
    setCastControlCallbacks,
    hasCastMedia,
    loadPlaylistAndCast,
    castSetOrder,
    castSetRepeatMode,
    extractTracksFromDOM
} from './chromecast.js';

import {
    detectiOS,
    detectAndroid,
    logDeviceInfo,
    silenceLocalPlayer,
    enableLocalPlayer,
    clearMediaSession,
    setupLocalMediaSession,
    updateMediaSessionPosition,
    extractMetadataFromDOM
} from './playerUtils.js';

import {
    setupAndroidAutoMediaSession
} from './androidAuto.js';

import {
    showPlaybackErrorToast,
    showSuccessToast
} from '../common/toastSystem.js';

// Refactored managers
import { QueueManager, REPEAT_MODE_LABELS, REPEAT_MODE_ICONS, REPEAT_MODE_STYLES } from './queueManager.js';
import { StateManager } from './stateManager.js';
import { WakeLockManager } from './wakeLockManager.js';
import { QualityManager, QUALITY_LEVELS } from './qualityManager.js';
import { CrossfadeManager } from './crossfadeManager.js';
import { GapFiller } from './gapFiller.js';
import { isStoppingAtTrackEnd } from './sleepTimer.js';
import { TapeSides, isAutoReverse } from './tapeSides.js';
import { forgetLinkedTrack, initTrackLinks, linkedTrack } from './trackLink.js';
import { UISyncManager } from './uiSyncManager.js';
import { AutoAdvanceManager } from './autoAdvanceManager.js';
import { PlaybackManager } from './playbackManager.js';

/**
 * Timing constants
 */
const TIMING = {
    IOS_HELP_DISMISS: 10000,
};

/**
 * Main initialization function
 */
export function initPlayerControls() {
    // Get DOM elements
    const player = document.getElementById('main-player');
    const container = document.getElementById('bottom-player-container');
    const closeBtn = document.getElementById('close-bottom-player');
    const prevBtn = document.getElementById('prev-btn-bottom');
    const nextBtn = document.getElementById('next-btn-bottom');
    const trackItems = document.querySelectorAll('.track-item');
    const bottomTitle = document.getElementById('bottom-now-title');
    const bottomArtistAlbum = document.getElementById('bottom-now-artist-album');
    const bottomCover = document.getElementById('bottom-now-cover');
    const bottomNote = document.getElementById('bottom-now-note');
    
    // Extract mixtape slug from URL for unique storage keys
    // URL format: /play/share/mixtape-slug
    const getMixtapeSlug = () => {
        const match = window.location.pathname.match(/\/share\/([^\/]+)/);
        return match ? match[1] : 'default';
    };
    
    const mixtapeSlug = getMixtapeSlug();
    console.log(`🎵 Mixtape slug: ${mixtapeSlug}`);
    
    // Initialize managers with mixtape-specific storage
    const queueManager = new QueueManager(trackItems.length, mixtapeSlug);
    const stateManager = new StateManager(mixtapeSlug);
    const wakeLockManager = new WakeLockManager();
    const qualityManager = new QualityManager('audioQuality');
    const uiManager = new UISyncManager(container, trackItems, bottomTitle, bottomArtistAlbum, bottomCover, bottomNote);
    const playbackManager = new PlaybackManager(player, qualityManager, stateManager);
    const autoAdvanceManager = new AutoAdvanceManager(player, wakeLockManager);
    const tapeSides = new TapeSides(trackItems);
    const crossfadeManager = new CrossfadeManager(player, {
        nextIndex: () => {
            const current = playbackManager.getCurrentIndex();
            const next = queueManager.getNextTrack(current);
            // Repeat One plays the same track again: that is not a fade into another
            return next >= 0 && next < trackItems.length && next !== current ? next : -1;
        },
        startNext: (index) => playTrack(index, true),
        // A cast device plays the tracks itself; the sleep timer may stop at the end of this one,
        // and so may side A
        holdBack: () => checkCastingState() || isStoppingAtTrackEnd() || stopsAfterSideA(),
    });
    const gapFiller = new GapFiller(player, () => {
        if (checkCastingState() || isStoppingAtTrackEnd() || stopsAfterSideA()) return false;
        const next = queueManager.getNextTrack(playbackManager.getCurrentIndex());
        return next >= 0 && next < trackItems.length;
    });
    
    // Casting state
    let isCurrentlyCasting = false;
    
    // Guard flag for document click listener
    let documentClickHandlerInstalled = false;
    
    // Log device capabilities
    logDeviceInfo();
    
    console.log('🎮 PlayerControls initialized (v3.0 - Refactored)');
    
    // =========================================================================
    // HELPER FUNCTIONS
    // =========================================================================
    
    const checkCastingState = () => {
        return globalCastingState || isCurrentlyCasting;
    };
    
    /**
     * Whether the tape runs out when the track playing now ends: the last one of side A, in the
     * cassette view. Not in shuffle, where the tracks don't follow the sides.
     */
    const stopsAfterSideA = () => (
        tapeSides.isLastOfSideA(playbackManager.getCurrentIndex()) &&
        document.body.classList.contains('cassette-mode') &&
        !isAutoReverse() &&
        !queueManager.isShuffleEnabled() &&
        queueManager.getRepeatMode() !== 'one'
    );
    
    /**
     * Stops at the end of side A, with side B ready: whatever starts the music again, the button
     * in the cassette view or the lock screen, then starts side B.
     */
    const waitAtSideB = (index) => {
        console.log('📼 End of side A: waiting for the listener to turn the tape over');
        // Before the track changes, so the cassette view keeps showing side A
        document.dispatchEvent(new CustomEvent('side-a-ended'));
        
        const track = trackItems[index];
        playbackManager.loadTrack(index, track.dataset.path, null);
        uiManager.updateUIForTrack(index);
        updateLocalMediaSession(extractMetadataFromDOM(track));
        playbackManager.saveCurrentState(track.dataset.title);
        wakeLockManager.release();
        syncPlayIcons();
    };
    
    const onlyWhenNotCasting = (handler) => {
        return function (...args) {
            if (!checkCastingState()) {
                handler.apply(this, args);
            }
        };
    };
    
    const createCastAwareHandler = (castHandler, localHandler) => {
        return () => {
            if (checkCastingState()) {
                castHandler();
            } else {
                localHandler();
            }
        };
    };
    
    const getSafeTrackIndex = () => {
        const currentIndex = playbackManager.getCurrentIndex();
        if (trackItems.length === 0) {
            return -1;
        }
        if (currentIndex >= 0 && currentIndex < trackItems.length) {
            return currentIndex;
        }
        return 0;
    };
    
    const ensureTrackLoadedAndPlay = () => {
        const index = getSafeTrackIndex();
        if (index === -1) {
            console.warn('⚠️ No tracks available to play');
            return;
        }
        
        if (!playbackManager.hasSource()) {
            console.log('🎵 Loading track before play:', index);
            playTrack(index);
            setTimeout(() => syncPlayIcons(), 100);
        } else {
            player.play().catch(err => console.error("Resume failed:", err));
        }
    };
    
    // =========================================================================
    // MEDIA SESSION MANAGEMENT
    // =========================================================================
    
    const updateLocalMediaSession = (metadata) => {
        if (checkCastingState()) {
            console.log('⭕️ Skipping Media Session - Chromecast handles it');
            return;
        }
        
        const androidInfo = detectAndroid();
        
        if (androidInfo) {
            console.log('Using Android-optimized Media Session');
            setupAndroidAutoMediaSession(metadata, playerControlsAPI, player);
        } else if (detectiOS()) {
            console.log('Using iOS Media Session');
            setupLocalMediaSession(metadata, playerControlsAPI);
        } else {
            console.log('Using desktop Media Session');
            setupLocalMediaSession(metadata, playerControlsAPI);
        }
    };
    
    const updatePositionState = () => {
        if (checkCastingState()) return;
        updateMediaSessionPosition(
            playbackManager.getCurrentTime(),
            playbackManager.getDuration(),
            player.playbackRate
        );
    };
    
    // =========================================================================
    // PREFETCH
    // =========================================================================
    
    const prefetchNextTrack = async (currentIdx) => {
        const nextIdx = queueManager.getNextTrack(currentIdx, { skipRepeatOne: true });
        
        if (nextIdx < 0 || nextIdx >= trackItems.length || nextIdx === currentIdx) {
            console.log('🚫 No next track to prefetch');
            return;
        }
        
        const nextTrack = trackItems[nextIdx];
        if (!nextTrack) return;
        
        const audioUrl = qualityManager.buildAudioUrl(nextTrack.dataset.path);
        
        const repeatInfo = queueManager.getRepeatMode() !== 'off' ? ` (repeat: ${queueManager.getRepeatMode()})` : '';
        console.log(`🔥 Prefetching next track${repeatInfo}:`, nextTrack.dataset.title);
        
        const doPrefetch = async () => {
            try {
                if ('caches' in window) {
                    const cached = await caches.match(audioUrl);
                    if (cached) {
                        console.log('✅ Next track already cached');
                        return;
                    }
                }
                
                await fetch(audioUrl, {
                    method: 'GET',
                    credentials: 'include'
                });
                
                console.log('✅ Next track prefetch initiated');
            } catch (error) {
                console.warn('⚠️ Prefetch failed (not critical):', error.message);
            }
        };
        
        if (typeof window !== 'undefined' && 'requestIdleCallback' in window) {
            window.requestIdleCallback(() => doPrefetch());
        } else {
            setTimeout(() => doPrefetch(), 0);
        }
    };
    
    // =========================================================================
    // CORE PLAYBACK FUNCTIONS
    // =========================================================================
    
    /**
     * Play a track
     * @param {number} index - Track index
     * @param {boolean} isAutoAdvance - True if auto-advance (not user-initiated)
     */
    const playTrack = (index, isAutoAdvance = false) => {
        console.log(`🎵 playTrack(${index}), auto-advance: ${isAutoAdvance}, casting: ${checkCastingState()}`);
        
        // A track the listener picks starts as usual, also in the middle of a fade
        if (!isAutoAdvance) {
            crossfadeManager.cancel();
        }
        
        if (checkCastingState()) {
            console.log(`📡 Routing to Chromecast`);
            castJumpToTrack(index);
            uiManager.updateUIForTrack(index);
            playbackManager.setCurrentIndex(index);
            return;
        }
        
        console.log(`📊 Playing locally`);
        
        if (index === playbackManager.getCurrentIndex() && player.src !== '') {
            player.play().catch(e => console.log('Autoplay prevented:', e));
            return;
        }
        
        if (index < 0 || index >= trackItems.length) {
            stopPlayback();
            return;
        }
        
        const track = trackItems[index];
        
        // Next or previous from the lock screen: loading the track leaves a gap as well
        if (document.hidden) gapFiller.start();
        
        // Load track
        playbackManager.loadTrack(index, track.dataset.path, null);
        
        // Update UI
        uiManager.updateUIForTrack(index);
        
        // Update Media Session
        const metadata = extractMetadataFromDOM(track);
        updateLocalMediaSession(metadata);
        
        // Play with appropriate strategy
        if (isAutoAdvance) {
            autoAdvanceManager.attemptAutoAdvancePlay();
        } else {
            autoAdvanceManager.attemptStandardPlay();
        }
        
        // Prefetch next track
        prefetchNextTrack(index);
    };
    
    const togglePlayPause = () => {
        if (checkCastingState()) {
            castTogglePlayPause();
            return;
        }
        
        if (!playbackManager.hasSource()) {
            console.log('🎵 No source, loading track...');
            ensureTrackLoadedAndPlay();
            return;
        }
        
        if (player.paused) {
            player.play().catch(err => console.error("Play failed:", err));
        } else {
            player.pause();
        }
    };
    
    const stopPlayback = () => {
        crossfadeManager.cancel();
        gapFiller.stop();
        playbackManager.stop();
        uiManager.hidePlayer();
        uiManager.setActiveTrack(null);
        // A paused player sends no pause event when it stops, so the play buttons are reset here
        syncPlayIcons();
        
        clearMediaSession();
    };
    
    const syncPlayIcons = () => {
        const isPlaying = (
            (checkCastingState() && isCastPlaying()) ||
            (!checkCastingState() && !player.paused)
        );
        uiManager.syncPlayIcons(playbackManager.getCurrentIndex(), isPlaying);
    };
    
    // =========================================================================
    // QUALITY MANAGEMENT
    // =========================================================================
    
    const initQualitySelector = () => {
        const qualityBtn = document.getElementById('quality-btn-bottom');
        const qualityMenu = document.getElementById('quality-menu');
        
        if (!qualityBtn || !qualityMenu) return;
        
        updateQualityButtonText();
        
        qualityBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            qualityMenu.classList.toggle('show');
        });
        
        if (!documentClickHandlerInstalled) {
            document.addEventListener('click', (e) => {
                const qualityBtn = document.getElementById('quality-btn-bottom');
                const qualityMenu = document.getElementById('quality-menu');
                
                if (qualityBtn && qualityMenu &&
                    !qualityBtn.contains(e.target) &&
                    !qualityMenu.contains(e.target)) {
                    qualityMenu.classList.remove('show');
                }
            });
            documentClickHandlerInstalled = true;
        }
        
        qualityMenu.querySelectorAll('.quality-option').forEach(option => {
            option.addEventListener('click', (e) => {
                e.preventDefault();
                const newQuality = option.dataset.quality;
                
                if (newQuality !== qualityManager.getQuality()) {
                    changeQuality(newQuality);
                }
                
                qualityMenu.classList.remove('show');
            });
        });
    };
    
    const updateQualityButtonText = () => {
        const qualityBtn = document.getElementById('quality-btn-bottom');
        if (!qualityBtn) return;
        
        const qualityLabel = qualityManager.getQualityLabel();
        
        qualityBtn.textContent = '';
        const icon = document.createElement('i');
        icon.className = 'bi bi-gear-fill me-1';
        qualityBtn.appendChild(icon);
        qualityBtn.appendChild(document.createTextNode(qualityLabel));
    };
    
    const updateQualityMenuState = (quality) => {
        document.querySelectorAll('.quality-option').forEach(opt => {
            const checkIcon = opt.querySelector('.bi-check2');
            if (opt.dataset.quality === quality) {
                opt.classList.add('active');
                if (checkIcon) checkIcon.style.display = 'inline';
            } else {
                opt.classList.remove('active');
                if (checkIcon) checkIcon.style.display = 'none';
            }
        });
    };
    
    // Cassette mode plays the cassette sound: reload the current track in it, or out of it, at
    // the same position, without starting a paused track. The position is only applied to the
    // address it was asked for: a track chosen meanwhile starts where it should. Playback is
    // resumed at once rather than when loaded, so a pause meanwhile is not undone.
    let pendingModePosition = null;
    const reloadForPlayerMode = () => {
        const currentIndex = playbackManager.getCurrentIndex();
        if (currentIndex < 0 || !player.src || checkCastingState()) return;

        const url = new URL(qualityManager.buildAudioUrl(trackItems[currentIndex].dataset.path), window.location.href);
        if (url.href === player.src) return;

        const wasPlaying = !player.paused;
        // Switching twice before the first reload has loaded keeps the position from before both
        const position = pendingModePosition ?? player.currentTime;
        pendingModePosition = position;
        player.addEventListener('loadedmetadata', () => {
            if (player.src !== url.href) return;
            pendingModePosition = null;
            player.currentTime = position;
        }, { once: true });
        player.src = url.href;
        if (wasPlaying) player.play().catch(err => console.warn('Could not resume after mode change:', err));
    };

    document.addEventListener('player-mode-changed', reloadForPlayerMode);

    const changeQuality = (newQuality) => {
        qualityManager.setQuality(newQuality);
        
        updateQualityButtonText();
        updateQualityMenuState(newQuality);
        
        const currentIndex = playbackManager.getCurrentIndex();
        if (currentIndex >= 0 && player.src && !checkCastingState()) {
            const wasPlaying = !player.paused;
            const {currentTime} = player;
            
            playTrack(currentIndex);
            
            if (wasPlaying) {
                player.currentTime = currentTime;
            }
        }
        
        showSuccessToast(`Quality changed to ${qualityManager.getQualityLabel(newQuality)}`);
        // The download for offline play is in the quality the player plays
        document.dispatchEvent(new CustomEvent('audio-quality-changed', { detail: { quality: newQuality } }));
    };
    
    // =========================================================================
    // SHUFFLE & REPEAT UI
    // =========================================================================
    
    const updateShuffleButton = () => {
        const shuffleBtn = document.getElementById('shuffle-btn-bottom');
        if (!shuffleBtn) return;
        
        if (queueManager.isShuffleEnabled()) {
            shuffleBtn.classList.remove('btn-outline-light');
            shuffleBtn.classList.add('btn-light');
            shuffleBtn.title = 'Shuffle: ON';
        } else {
            shuffleBtn.classList.remove('btn-light');
            shuffleBtn.classList.add('btn-outline-light');
            shuffleBtn.title = 'Shuffle: OFF';
        }
    };
    
    // The order the tracks play in: the shuffle order, or as listed
    const playOrder = () => queueManager.isShuffleEnabled()
        ? queueManager.getShuffleOrder()
        : Array.from({ length: trackItems.length }, (_, index) => index);
    
    const toggleShuffle = () => {
        queueManager.toggleShuffle();
        updateShuffleButton();
        if (checkCastingState()) castSetOrder(playOrder());
    };
    
    const updateRepeatButton = () => {
        const repeatBtn = document.getElementById('repeat-btn-bottom');
        if (!repeatBtn) return;
        
        const mode = queueManager.getRepeatMode();
        
        Object.values(REPEAT_MODE_STYLES).forEach(cls => {
            repeatBtn.classList.remove(cls);
        });
        
        const styleClass = REPEAT_MODE_STYLES[mode];
        repeatBtn.classList.add(styleClass);
        
        const iconClass = REPEAT_MODE_ICONS[mode];
        repeatBtn.textContent = '';
        
        const icon = document.createElement('i');
        icon.className = iconClass;
        repeatBtn.appendChild(icon);
        
        const label = REPEAT_MODE_LABELS[mode];
        repeatBtn.title = `Repeat: ${label}`;
    };
    
    const cycleRepeatMode = () => {
        queueManager.cycleRepeatMode();
        updateRepeatButton();
        if (checkCastingState()) castSetRepeatMode(queueManager.getRepeatMode());
    };
    
    const updateCrossfadeButton = () => {
        const crossfadeBtn = document.getElementById('crossfade-btn-bottom');
        if (!crossfadeBtn) return;
        
        // Not offered where a page can't set the volume (iOS)
        crossfadeBtn.hidden = !crossfadeManager.isSupported();
        
        const on = crossfadeManager.isEnabled();
        crossfadeBtn.classList.toggle('btn-light', on);
        crossfadeBtn.classList.toggle('btn-outline-light', !on);
        crossfadeBtn.setAttribute('aria-pressed', String(on));
        crossfadeBtn.title = `Crossfade: ${on ? 'ON' : 'OFF'}`;
    };
    
    const toggleCrossfade = () => {
        crossfadeManager.setEnabled(!crossfadeManager.isEnabled());
        updateCrossfadeButton();
    };
    
    // =========================================================================
    // PLAYER CONTROLS API
    // =========================================================================
    
    const playerControlsAPI = {
        // Between two tracks the player itself doesn't play, but the music goes on
        isBetweenTracks: () => gapFiller.isActive(),
        play: () => {
            if (player.paused) {
                player.play().catch(err => console.error("Play failed:", err));
            }
        },
        pause: () => {
            if (!player.paused) {
                player.pause();
            }
        },
        next: () => {
            const nextIdx = queueManager.getNextTrack(playbackManager.getCurrentIndex());
            if (nextIdx >= 0 && nextIdx < trackItems.length) {
                playTrack(nextIdx);
            } else {
                console.log('🚗 No next track available');
            }
        },
        previous: () => {
            const prevIdx = queueManager.getPreviousTrack(playbackManager.getCurrentIndex());
            if (prevIdx >= 0 && prevIdx < trackItems.length) {
                playTrack(prevIdx);
            } else {
                console.log('🚗 No previous track available');
            }
        },
        jumpTo: (index) => {
            if (index >= 0 && index < trackItems.length) {
                playTrack(index);
            }
        },
        // While casting the page's Media Session is emptied, so no seek comes from it then
        seek: (time) => {
            if (!checkCastingState()) {
                playbackManager.seek(time);
            }
        }
    };
    
    // =========================================================================
    // AUDIO CONTROL INTERCEPTION
    // =========================================================================
    
    const setupAudioControlInterception = () => {
        player.addEventListener('play', (e) => {
            if (checkCastingState()) {
                e.preventDefault();
                e.stopPropagation();
                e.stopImmediatePropagation();
                player.pause();
                castPlay();
                return false;
            }
            
            if (!playbackManager.hasSource()) {
                e.preventDefault();
                e.stopPropagation();
                e.stopImmediatePropagation();
                console.log('🎵 Native play button clicked - loading track first');
                ensureTrackLoadedAndPlay();
                return false;
            }
        }, true);
        
        player.addEventListener('pause', (e) => {
            if (checkCastingState()) {
                e.stopPropagation();
                castPause();
            }
        });
        
        player.addEventListener('seeking', (e) => {
            if (checkCastingState()) {
                e.preventDefault();
                e.stopPropagation();
            }
        }, true);
        
        player.addEventListener('loadeddata', (e) => {
            if (checkCastingState()) {
                e.stopPropagation();
                player.pause();
            }
        }, true);
        
        player.addEventListener('loadedmetadata', (e) => {
            if (checkCastingState()) {
                e.stopPropagation();
            }
        }, true);
    };
    
    // =========================================================================
    // EVENT LISTENERS
    // =========================================================================
    
    const initEventListeners = () => {
        // Error handling
        let errorRetryCount = 0;
        const MAX_RETRY_ATTEMPTS = 3;
        let hasShownTerminalErrorToast = false;
        
        player?.addEventListener('error', (e) => {
            const error = player.error;
            console.error('Player error:', error);
            
            if (!error) return;
            
            // Don't show errors if we're casting - these are expected during cast transitions
            if (checkCastingState()) {
                console.log('Ignoring player error during casting');
                return;
            }
            
            if (errorRetryCount >= MAX_RETRY_ATTEMPTS) {
                if (!hasShownTerminalErrorToast) {
                    showPlaybackErrorToast(
                        'Playback failed after multiple attempts. Please check your connection or try a different quality setting.',
                        10000
                    );
                    hasShownTerminalErrorToast = true;
                }
                return;
            }
            
            const errorCode = error.code;
            let shouldRetry = false;
            let retryDelay = 1000;
            
            switch (errorCode) {
                case MediaError.MEDIA_ERR_NETWORK:
                    console.warn('Network error - will retry');
                    shouldRetry = true;
                    retryDelay = Math.min(1000 * Math.pow(2, errorRetryCount), 5000);
                    break;
                case MediaError.MEDIA_ERR_DECODE:
                    console.error('Decode error - media may be corrupted');
                    showPlaybackErrorToast('Media file appears to be corrupted. Try switching quality.');
                    break;
                case MediaError.MEDIA_ERR_SRC_NOT_SUPPORTED:
                    console.error('Source not supported');
                    showPlaybackErrorToast('This audio format is not supported by your browser.');
                    break;
                case MediaError.MEDIA_ERR_ABORTED:
                    console.warn('Playback aborted by user');
                    break;
                default:
                    console.error('Unknown media error:', errorCode);
                    shouldRetry = true;
                    retryDelay = 2000;
            }
            
            if (shouldRetry && playbackManager.getCurrentIndex() >= 0) {
                errorRetryCount++;
                console.log(`🔄 Retry attempt ${errorRetryCount}/${MAX_RETRY_ATTEMPTS} in ${retryDelay}ms`);
                
                setTimeout(() => {
                    const currentTime = player.currentTime || 0;
                    playTrack(playbackManager.getCurrentIndex());
                    
                    if (currentTime > 0) {
                        setTimeout(() => {
                            player.currentTime = currentTime;
                        }, 500);
                    }
                }, retryDelay);
            }
        });
        
        player?.addEventListener('stalled', () => {
            console.warn('⚠️ Playback stalled, attempting to recover...');
            const currentIndex = playbackManager.getCurrentIndex();
            const track = trackItems[currentIndex];
            playbackManager.saveCurrentState(track?.dataset.title);
        });
        
        player?.addEventListener('waiting', () => {
            console.log('⏳ Buffering...');
        });
        
        player?.addEventListener('playing', () => {
            console.log('▶️ Playback resumed');
            errorRetryCount = 0;
            hasShownTerminalErrorToast = false;
        });
        
        player?.addEventListener('canplaythrough', () => {
            console.log('✅ Track ready for uninterrupted playback');
        });
        
        // Track ended - auto-advance
        player?.addEventListener('ended', () => {
            syncPlayIcons();
            const currentIndex = playbackManager.getCurrentIndex();
            const trackElement = trackItems[currentIndex];
            const trackTitle = trackElement?.dataset.title || 'Unknown';
            console.log('✅ Track ended:', trackTitle);
            console.log('🔍 State check:', {
                currentIndex,
                totalTracks: trackItems.length,
                repeatMode: queueManager.getRepeatMode(),
                isShuffled: queueManager.isShuffleEnabled(),
                wakeLockActive: wakeLockManager.isActive(),
                isCasting: checkCastingState(),
                playerPaused: player.paused,
                playerEnded: player.ended
            });
            
            if (!checkCastingState()) {
                playbackManager.saveCurrentState(trackTitle);
                
                const nextIndex = queueManager.getNextTrack(currentIndex);
                console.log('📋 Next track calculation:', {
                    currentIndex,
                    nextIndex,
                    willAdvance: nextIndex >= 0 && nextIndex < trackItems.length
                });
                
                if (stopsAfterSideA()) {
                    waitAtSideB(nextIndex);
                } else if (nextIndex >= 0 && nextIndex < trackItems.length) {
                    const shuffleMode = queueManager.isShuffleEnabled() ? '🔀 shuffle' : '▶️ sequential';
                    const repeatInfo = queueManager.getRepeatMode() !== 'off' ? ` (repeat: ${queueManager.getRepeatMode()})` : '';
                    const nextTrack = trackItems[nextIndex];
                    const nextTitle = nextTrack?.dataset.title || 'Unknown';
                    
                    console.log(`🎵 Auto-advancing to next track (${shuffleMode}${repeatInfo})`);
                    console.log(`   From: "${trackTitle}" (${currentIndex})`);
                    console.log(`   To: "${nextTitle}" (${nextIndex})`);
                    console.log(`   Wake lock: ${wakeLockManager.isActive() ? 'ACTIVE ✅' : 'INACTIVE ❌'}`);
                    
                    playTrack(nextIndex, true);
                } else {
                    console.log('🏁 Reached end of playlist');
                    stateManager.clearPlaybackState();
                    wakeLockManager.release();
                }
            }
        });
        
        const handleAudioProgress = onlyWhenNotCasting(() => {
            uiManager.updateProgress(playbackManager.getCurrentTime(), playbackManager.getDuration());
        });
        player?.addEventListener('timeupdate', handleAudioProgress);
        player?.addEventListener('loadedmetadata', handleAudioProgress);
        player?.addEventListener('seeked', handleAudioProgress);
        
        // Play event - start autosave and wake lock
        player?.addEventListener('play', () => {
            autoAdvanceManager.setTransitioning(false);
            
            const currentIndex = playbackManager.getCurrentIndex();
            const track = trackItems[currentIndex];
            playbackManager.startAutoSave(track?.dataset.title);
            
            wakeLockManager.acquire();
            
            // Update play/pause icons
            syncPlayIcons();
        });
        
        // Pause event - save and consider wake lock release
        player?.addEventListener('pause', () => {
            const currentIndex = playbackManager.getCurrentIndex();
            const track = trackItems[currentIndex];
            playbackManager.saveCurrentState(track?.dataset.title);
            playbackManager.stopAutoSave();
            
            if (!autoAdvanceManager.isTransitioningTracks()) {
                wakeLockManager.release();
            } else {
                console.log('⏭️ Pause during transition - keeping wake lock');
            }
            
            // Update play/pause icons
            syncPlayIcons();
        });
        
        const handlePositionUpdate = onlyWhenNotCasting(updatePositionState);
        player?.addEventListener('loadedmetadata', handlePositionUpdate);
        player?.addEventListener('play', handlePositionUpdate);
        player?.addEventListener('pause', handlePositionUpdate);
        player?.addEventListener('ratechange', handlePositionUpdate);
        player?.addEventListener('seeked', handlePositionUpdate);
        
        let lastPositionUpdate = 0;
        player?.addEventListener('timeupdate', onlyWhenNotCasting(() => {
            const now = Date.now();
            if (now - lastPositionUpdate >= 1000) {
                updatePositionState();
                lastPositionUpdate = now;
            }
        }));
        
        // Button event listeners
        // "Play mixtape": starts the mixtape (or the track it was at), and pauses or resumes it
        const bigPlayBtn = document.getElementById('big-play-btn');
        bigPlayBtn?.addEventListener('click', togglePlayPause);

        prevBtn?.addEventListener('click', createCastAwareHandler(
            castPrevious,
            () => {
                const prevIndex = queueManager.getPreviousTrack(playbackManager.getCurrentIndex());
                if (prevIndex >= 0) {
                    playTrack(prevIndex);
                } else {
                    console.log('⏮️ At start of playlist');
                }
            }
        ));
        
        nextBtn?.addEventListener('click', createCastAwareHandler(
            castNext,
            () => {
                const nextIndex = queueManager.getNextTrack(playbackManager.getCurrentIndex());
                if (nextIndex >= 0 && nextIndex < trackItems.length) {
                    playTrack(nextIndex);
                } else {
                    console.log('⏭️ At end of playlist');
                }
            }
        ));
        
        const shuffleBtn = document.getElementById('shuffle-btn-bottom');
        shuffleBtn?.addEventListener('click', toggleShuffle);
        
        const repeatBtn = document.getElementById('repeat-btn-bottom');
        repeatBtn?.addEventListener('click', cycleRepeatMode);
        
        const crossfadeBtn = document.getElementById('crossfade-btn-bottom');
        crossfadeBtn?.addEventListener('click', toggleCrossfade);
        
        closeBtn?.addEventListener('click', stopPlayback);
        
        trackItems.forEach((item, i) => {
            const overlayBtn = item.querySelector('.play-overlay-btn');
            if (!overlayBtn) return;
            
            overlayBtn.addEventListener('click', (e) => {
                e.preventDefault();
                e.stopPropagation();
                e.stopImmediatePropagation();
                
                if (i === playbackManager.getCurrentIndex()) {
                    togglePlayPause();
                } else {
                    playTrack(i);
                }
            });
        });

        // The page renders the play buttons disabled, so a click before this point isn't lost
        // without a sign: now they can start the mixtape
        if (bigPlayBtn) bigPlayBtn.disabled = false;
        trackItems.forEach(item => {
            const overlayBtn = item.querySelector('.play-overlay-btn');
            if (overlayBtn) overlayBtn.disabled = false;
        });
    };
    
    // =========================================================================
    // CAST LISTENERS
    // =========================================================================
    
    const initCastListeners = () => {
        setCastControlCallbacks({
            onCastStart: () => {
                console.log('🚀 Cast session started');
                isCurrentlyCasting = true;
                document.getElementById('cast-button')?.classList.add('connected');
                // The cast device carries on from the track and the moment the listener is at
                const startIndex = Math.max(playbackManager.getCurrentIndex(), 0);
                const startTime = player.currentTime || 0;
                crossfadeManager.cancel();
                gapFiller.stop();
                silenceLocalPlayer();
                if (!hasCastMedia()) {
                    loadPlaylistAndCast(extractTracksFromDOM(), startIndex, startTime, {
                        order: playOrder(),
                        repeat: queueManager.getRepeatMode(),
                    });
                }
                clearMediaSession();
                syncPlayIcons();
            },
            onCastEnd: ({ time = 0, paused = false } = {}) => {
                console.log('🛑 Cast session ended');
                isCurrentlyCasting = false;
                document.getElementById('cast-button')?.classList.remove('connected');
                enableLocalPlayer();
                
                const currentIndex = playbackManager.getCurrentIndex();
                if (currentIndex >= 0 && currentIndex < trackItems.length) {
                    const track = trackItems[currentIndex];
                    
                    // Reload track into local player, at the moment the cast device was at
                    console.log('📱 Reloading track into local player after casting');
                    playbackManager.loadTrack(currentIndex, track.dataset.path, null);
                    playbackManager.seekWhenReady(time);
                    
                    // Update Media Session
                    const metadata = extractMetadataFromDOM(track);
                    updateLocalMediaSession(metadata);
                    
                    // Carry on playing here only if the cast device was playing
                    if (!paused) {
                        player.play().catch(err => {
                            console.warn('Could not auto-resume after casting:', err);
                            // Not critical - user can manually play
                        });
                    }
                }
                
                syncPlayIcons();
            },
            onTrackChange: (newIndex) => {
                console.log(`🎵 Chromecast track changed to: ${newIndex}`);
                uiManager.updateUIForTrack(newIndex);
                playbackManager.setCurrentIndex(newIndex);
            },
            onPlayStateChange: (isPlaying) => {
                console.log(`▶️ Chromecast play state: ${isPlaying ? 'playing' : 'paused'}`);
                syncPlayIcons();
            },
            onTimeUpdate: (currentTime, duration) => {
                // Update progress bar while casting
                uiManager.updateProgress(currentTime, duration);
            }
        });
    };
    
    // =========================================================================
    // AUTO-START HANDLING
    // =========================================================================
    
    const handleAutoStart = () => {
        if (trackItems.length === 0) return;
        
        if (window.location.hash === '#play') {
            setTimeout(() => playTrack(0), 500);
        } else if (sessionStorage.getItem('startPlaybackNow')) {
            sessionStorage.removeItem('startPlaybackNow');
            playTrack(0);
        }
    };
    
    /**
     * Makes a track ready without playing it, for a link to that track: the play button starts it.
     */
    const waitAtTrack = (index) => {
        crossfadeManager.cancel();
        playbackManager.pause();
        const track = trackItems[index];
        playbackManager.loadTrack(index, track.dataset.path, null);
        uiManager.applyRestoredUIState(index);
        updateLocalMediaSession(extractMetadataFromDOM(track));
    };
    
    player?.addEventListener('play', forgetLinkedTrack);
    
    // Another link to this mixtape, opened in the same tab, only changes the part after the #
    window.addEventListener('hashchange', () => {
        const index = linkedTrack(trackItems.length);
        if (index >= 0 && !checkCastingState()) waitAtTrack(index);
    });
    
    // =========================================================================
    // VISIBILITY CHANGE HANDLER
    // =========================================================================
    
    document.addEventListener('visibilitychange', () => {
        if (document.hidden) {
            console.log('👁️ Page hidden (app backgrounded or screen locked)');
            
            if (player && !player.paused && !checkCastingState()) {
                wakeLockManager.acquire();
                
                if ('mediaSession' in navigator) {
                    navigator.mediaSession.playbackState = 'playing';
                    console.log('📱 Reinforced Media Session state: playing');
                }
            }
        } else {
            console.log('👁️ Page visible (app foregrounded)');
        }
    });
    
    // =========================================================================
    // INITIALIZATION SEQUENCE
    // =========================================================================
    
    // 1. Initialize UI components
    initQualitySelector();
    setupAudioControlInterception();
    initCastListeners();
    initEventListeners();
    initTrackLinks(trackItems);
    
    // 2. Restore state
    queueManager.restoreShuffleState();
    updateShuffleButton();
    
    queueManager.restoreRepeatMode();
    updateRepeatButton();
    
    updateCrossfadeButton();
    
    // 3. A link to one track goes before where the listener left off
    const linkedIndex = linkedTrack(trackItems.length);
    if (linkedIndex >= 0) {
        waitAtTrack(linkedIndex);
        return {
            playTrack,
            syncPlayIcons,
            changeQuality,
        };
    }
    
    // 4. Restore playback position if available
    const savedState = stateManager.restorePlaybackState();
    if (savedState && savedState.track < trackItems.length) {
        // Validate that the saved track title matches actual track at that index
        const actualTrack = trackItems[savedState.track];
        const savedTitle = savedState.title;
        const actualTitle = actualTrack?.dataset.title;
        
        // Check if titles match (allowing for minor differences)
        const titlesMatch = actualTitle && (
            actualTitle === savedTitle ||
            actualTitle.toLowerCase().includes(savedTitle.toLowerCase()) ||
            savedTitle.toLowerCase().includes(actualTitle.toLowerCase())
        );
        
        if (!titlesMatch) {
            console.warn('⚠️ Saved state points to wrong track!');
            console.warn(`   Expected: "${savedTitle}" at index ${savedState.track}`);
            console.warn(`   Found: "${actualTitle}" at index ${savedState.track}`);
            console.warn('   Clearing invalid state and starting fresh');
            stateManager.clearPlaybackState();
            playbackManager.setCurrentIndex(0);
            handleAutoStart();
            return {
                playTrack,
                syncPlayIcons,
                changeQuality,
            };
        }
        
        playbackManager.setCurrentIndex(savedState.track);
        
        const track = trackItems[savedState.track];
        if (!track) {
            console.warn('⚠️ Cannot restore track: index out of range');
            playbackManager.setCurrentIndex(0);
            handleAutoStart();
            return {
                playTrack,
                syncPlayIcons,
                changeQuality,
            };
        }
        
        // Apply restored UI state
        uiManager.applyRestoredUIState(savedState.track);
        
        // Load track without playing
        player.src = qualityManager.buildAudioUrl(track.dataset.path);
        player.load();
        console.log('🎵 Loaded track for restoration:', savedState.track);
        
        // Update Media Session
        const metadata = extractMetadataFromDOM(track);
        updateLocalMediaSession(metadata);
        
        // Seek on first play
        let restoredSeekTime = savedState.time;
        const handleRestoredPlay = () => {
            if (player && playbackManager.getCurrentIndex() === savedState.track && restoredSeekTime > 0) {
                playbackManager.seekWhenReady(restoredSeekTime);
                restoredSeekTime = 0;
            }
            player.removeEventListener('play', handleRestoredPlay);
        };
        player.addEventListener('play', handleRestoredPlay);
    } else {
        // No saved state - run auto-start logic
        handleAutoStart();
    }
    
    // =========================================================================
    // RETURN API
    // =========================================================================
    
    return {
        playTrack,
        syncPlayIcons,
        changeQuality,
    };
}
