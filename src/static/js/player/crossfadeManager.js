// static/js/player/crossfadeManager.js

/**
 * Lets one track fade into the next.
 *
 * The player element moves on to the next track a few seconds before the current one ends,
 * as it would at its end, so the rest of the player keeps working with that one element. A
 * second element, made only for the fade, plays the end of the track that is leaving: it
 * fades out while the player fades in.
 *
 * A page can't set the volume of an audio element on iOS: there the setting is not offered,
 * and a track ends as it did before.
 */

export const CROSSFADE = {
    SECONDS: 6,
    // A short track fades for at most this share of its length
    MAX_SHARE: 0.25,
    STEP_MS: 50,
    STORAGE_KEY: 'crossfade',
};

/**
 * Whether this browser lets a page set the volume of an audio element.
 */
export function canFadeVolume() {
    const probe = document.createElement('audio');
    probe.volume = 0.5;
    return probe.volume === 0.5;
}

export class CrossfadeManager {
    /**
     * @param {HTMLAudioElement} player - The player element
     * @param {Object} hooks
     * @param {Function} hooks.nextIndex - The track to fade into, or -1 for none
     * @param {Function} hooks.startNext - Starts that track in the player, as at the end of a track
     * @param {Function} hooks.holdBack - Whether the track must end as usual this time
     */
    constructor(player, { nextIndex, startNext, holdBack }) {
        this.player = player;
        this.nextIndex = nextIndex;
        this.startNext = startNext;
        this.holdBack = holdBack;

        this.supported = canFadeVolume();
        this.enabled = this.supported && localStorage.getItem(CROSSFADE.STORAGE_KEY) === 'on';

        this.tail = null;        // The element that plays the end of the leaving track
        this.timer = null;
        this.volume = 1;         // The player's volume before the fade
        this.switching = false;  // The player is changing to the next track
        this.failedSrc = null;   // A track whose end could not be played apart: it ends as usual

        player.addEventListener('timeupdate', () => this._check());
        // Paused by the listener or the sleep timer: the leaving track stops too
        player.addEventListener('pause', () => {
            if (this.tail && !this.switching && player.paused) this.cancel();
        });
    }

    isSupported() {
        return this.supported;
    }

    isEnabled() {
        return this.enabled;
    }

    setEnabled(on) {
        this.enabled = this.supported && on;
        try {
            localStorage.setItem(CROSSFADE.STORAGE_KEY, this.enabled ? 'on' : 'off');
        } catch (_e) { }
        if (!this.enabled) this.cancel();
        return this.enabled;
    }

    isFading() {
        return this.tail !== null;
    }

    /**
     * Stops the fade at once: the leaving track stops, the player plays at its own volume.
     */
    cancel() {
        if (!this.tail) return;
        console.log('⏹️ Crossfade cancelled');
        this._finish();
    }

    fadeLength(duration) {
        return Math.min(CROSSFADE.SECONDS, duration * CROSSFADE.MAX_SHARE);
    }

    _check() {
        const player = this.player;
        if (!this.enabled || this.tail || this.holdBack()) return;
        if (player.paused || player.seeking || player.currentSrc === this.failedSrc) return;
        if (!Number.isFinite(player.duration) || player.duration <= 0) return;

        const fade = this.fadeLength(player.duration);
        if (player.duration - player.currentTime > fade) return;

        const next = this.nextIndex();
        if (next < 0) return;

        this._start(next, fade);
    }

    _start(next, fade) {
        const player = this.player;
        const src = player.currentSrc;
        console.log(`🎚️ Crossfade into track ${next} over ${fade.toFixed(1)}s`);

        const tail = document.createElement('audio');
        tail.crossOrigin = player.crossOrigin;
        tail.preload = 'auto';
        tail.muted = player.muted;
        tail.volume = player.volume;
        tail.src = src;
        tail.currentTime = player.currentTime;

        this.tail = tail;
        this.volume = player.volume;

        tail.play()
            .then(() => {
                if (this.tail !== tail) return;  // Cancelled meanwhile
                if (player.currentSrc !== src || player.ended) {
                    // Too late: the track reached its end and moved on as usual
                    console.log('⏭️ Crossfade too late, the track ended as usual');
                    this._finish();
                    return;
                }
                // The leaving track picks up where the player is by now
                if (Math.abs(tail.currentTime - player.currentTime) > 0.1) {
                    tail.currentTime = player.currentTime;
                }
                tail.addEventListener('ended', () => {
                    if (this.tail === tail) this._finish();
                }, { once: true });

                player.volume = 0;
                this.switching = true;
                try {
                    this.startNext(next);
                } finally {
                    this.switching = false;
                }
                this._fade(tail, fade);
            })
            .catch(error => {
                console.warn('⚠️ Crossfade failed, the track ends as usual:', error?.message);
                if (this.tail === tail) {
                    this.failedSrc = src;
                    this._finish();
                }
            });
    }

    _fade(tail, fade) {
        const player = this.player;
        const target = this.volume;
        const started = performance.now();

        this.timer = setInterval(() => {
            const share = Math.min(1, (performance.now() - started) / (fade * 1000));
            // Equal power: together the two tracks sound as loud as one throughout
            tail.volume = target * Math.cos(share * Math.PI / 2);
            player.volume = target * Math.sin(share * Math.PI / 2);
            if (share >= 1) this._finish();
        }, CROSSFADE.STEP_MS);
    }

    _finish() {
        if (this.timer) {
            clearInterval(this.timer);
            this.timer = null;
        }
        const tail = this.tail;
        this.tail = null;
        if (tail) {
            tail.pause();
            tail.removeAttribute('src');
            tail.load();
        }
        this.player.volume = this.volume;
    }
}
