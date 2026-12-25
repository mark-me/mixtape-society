// static/js/player/gapFiller.js

/**
 * Keeps the sound on between two tracks on Android.
 *
 * Between two tracks nothing plays for a moment. Chrome then stops the service that lets it
 * play in the background, and with the phone locked Android doesn't let it start that service
 * again: the next track plays on, but without sound, until the phone is unlocked. So a silent
 * sound plays from just before the end of a track until the next one plays.
 */

export const GAP_FILLER = {
    // How long before the end of a track the silence starts
    LEAD_SECONDS: 5,
    // How long the next track has played when the silence stops
    OVERLAP_SECONDS: 1,
    // Chrome only counts a sound of more than 5 seconds as music
    CLIP_SECONDS: 10,
    // The silence stops when the next track doesn't start
    MAX_MS: 60_000,
};

/**
 * The address of a silent WAV file, made here so that it is there offline too.
 */
function silentClip(seconds) {
    const rate = 8000;
    const samples = seconds * rate;
    const view = new DataView(new ArrayBuffer(44 + samples));
    const text = (offset, value) => [...value].forEach((c, i) => view.setUint8(offset + i, c.charCodeAt(0)));

    text(0, 'RIFF');
    view.setUint32(4, 36 + samples, true);
    text(8, 'WAVEfmt ');
    view.setUint32(16, 16, true);    // Length of this block
    view.setUint16(20, 1, true);     // PCM
    view.setUint16(22, 1, true);     // Mono
    view.setUint32(24, rate, true);
    view.setUint32(28, rate, true);  // Bytes per second
    view.setUint16(32, 1, true);     // Bytes per sample
    view.setUint16(34, 8, true);     // Bits per sample
    text(36, 'data');
    view.setUint32(40, samples, true);
    new Uint8Array(view.buffer, 44).fill(128);  // Silence in 8 bits

    return URL.createObjectURL(new Blob([view.buffer], { type: 'audio/wav' }));
}

export class GapFiller {
    /**
     * @param {HTMLAudioElement} player - The player element
     * @param {Function} goesOn - Whether another track follows by itself when this one ends
     */
    constructor(player, goesOn) {
        this.player = player;
        this.goesOn = goesOn;
        this.active = false;
        this.timer = null;
        this.refusedAt = null;  // The track at which the browser refused the silence

        if (!/android/i.test(navigator.userAgent)) return;

        this.silence = document.createElement('audio');
        this.silence.preload = 'auto';
        this.silence.loop = true;
        this.silence.src = silentClip(GAP_FILLER.CLIP_SECONDS);

        player.addEventListener('timeupdate', () => this._check());
        // Also when the end came sooner than the length of the track said
        player.addEventListener('ended', () => {
            if (this.goesOn()) this.start();
        });
        // At the end of a track the player pauses too: only a pause before it stops the silence
        player.addEventListener('pause', () => {
            if (player.paused && !player.ended) this.stop();
        });
    }

    /**
     * Whether the silence plays, so the music goes on although the player itself may not play.
     */
    isActive() {
        return this.active;
    }

    start() {
        if (!this.silence || this.active || this.refusedAt === this.player.currentSrc) return;
        this.active = true;
        this.timer = setTimeout(() => this.stop(), GAP_FILLER.MAX_MS);
        this.silence.play().catch(error => {
            if (error?.name === 'AbortError') return;  // Stopped before it began
            console.warn('⚠️ No silence between the tracks:', error?.message);
            this.refusedAt = this.player.currentSrc;
            this.stop();
        });
    }

    stop() {
        if (!this.active) return;
        this.active = false;
        clearTimeout(this.timer);
        this.silence.pause();
    }

    _check() {
        const { paused, currentTime, duration } = this.player;
        if (paused) return;

        const nearEnd = Number.isFinite(duration) && duration - currentTime <= GAP_FILLER.LEAD_SECONDS;
        if (nearEnd && this.goesOn()) {
            this.start();
        } else if (currentTime >= GAP_FILLER.OVERLAP_SECONDS) {
            this.stop();
        }
    }
}
