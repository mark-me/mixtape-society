// static/js/common/qrShare.js

/**
 * Unified QR code sharing with regular and gift modes
 * Works across browser, editor, and player pages
 */

import { setupJCardTab, showCardSharing } from './jCard.js';
import { showLegacyToast } from './toastSystem.js';

// Store current state
let currentModalSlug = null;
let currentShareMode = 'regular'; // 'regular' or 'gift'
let giftSettings = {
    creator_name: '',
    unwrap_style: 'playful'
};

/**
 * Initialize QR sharing for a specific context
 * 
 * @param {Object} options - Configuration options
 * @param {string} options.shareButtonSelector - CSS selector for share button(s)
 * @param {string} options.modalId - ID of the QR modal
 * @param {Function} options.getSlug - Function to get the current mixtape slug
 * @param {boolean} options.autoShow - Whether button should always be visible (default: false)
 */
export function initQRShare(options = {}) {
    const {
        shareButtonSelector = '.qr-share-btn',
        modalId = 'qrShareModal',
        getSlug = null,
        autoShow = false
    } = options;

    const modal = initModal(modalId);
    if (!modal) {
        console.warn('QR share modal not found');
        return;
    }

    // Load the owner's saved gift preferences; a visitor has none, and asking would only get
    // the login page
    if (document.body.classList.contains('authenticated')) {
        loadGiftPreferences();
    }

    // Initialize all share buttons
    const shareButtons = document.querySelectorAll(shareButtonSelector);
    shareButtons.forEach(btn => {
        initShareButton(btn, modal, getSlug, autoShow);
    });

    // Setup modal controls
    setupModalControls(modal, getSlug);
    setupShareSettings();

    // Listen for dynamic updates (e.g., after save in editor)
    document.addEventListener('mixtape-saved', (e) => {
        updateShareButtons(shareButtonSelector, autoShow);
    });
}

/**
 * Initialize Bootstrap modal
 */
function initModal(modalId) {
    const modalEl = document.getElementById(modalId);
    if (!modalEl) return null;
    
    return new bootstrap.Modal(modalEl);
}

/**
 * Initialize a single share button
 */
function initShareButton(button, modal, getSlugFn, autoShow) {
    // Show button if autoShow or if slug exists
    if (autoShow) {
        button.style.display = '';
    } else {
        const slug = getSlugFromButton(button, getSlugFn);
        if (slug) {
            button.style.display = '';
        }
    }

    // Click handler
    button.addEventListener('click', (e) => {
        e.preventDefault();
        e.stopPropagation();
        
        const slug = getSlugFromButton(button, getSlugFn);
        if (slug) {
            showQRModal(modal, slug);
        } else {
            showError('Please save your mixtape first');
        }
    });
}

/**
 * Get slug from button or custom function
 */
function getSlugFromButton(button, getSlugFn) {
    // Try custom function first
    if (getSlugFn) {
        try {
            const slug = getSlugFn(button);
            if (slug) return slug;
        } catch (e) {
            console.warn('getSlugFn error:', e);
        }
    }
    
    // Try data attribute (browser page buttons)
    if (button && button.dataset && button.dataset.slug) {
        return button.dataset.slug;
    }
    
    // Try getting from editing input (editor page)
    const editingInput = document.getElementById('editing-slug');
    if (editingInput && editingInput.value) {
        return editingInput.value;
    }
    
    // Try getting from URL (player page)
    const shareMatch = window.location.pathname.match(/\/play\/share\/([^\/]+)/);
    if (shareMatch) {
        return decodeURIComponent(shareMatch[1]);
    }
    
    const giftMatch = window.location.pathname.match(/\/play\/gift\/([^\/]+)/);
    if (giftMatch) {
        return decodeURIComponent(giftMatch[1]);
    }
    
    // Try from preloaded data
    if (window.PRELOADED_MIXTAPE && window.PRELOADED_MIXTAPE.slug) {
        return window.PRELOADED_MIXTAPE.slug;
    }
    
    return null;
}

/**
 * Update visibility of share buttons after save
 */
function updateShareButtons(selector, autoShow) {
    if (autoShow) return; // Already always visible
    
    const buttons = document.querySelectorAll(selector);
    buttons.forEach(btn => {
        const slug = getSlugFromButton(btn, null);
        if (slug) {
            btn.style.display = '';
        }
    });
}

/**
 * Show QR modal
 */
function showQRModal(modal, slug) {
    currentModalSlug = slug;
    currentShareMode = 'regular';
    
    // Reset to regular share tab
    const regularTab = document.getElementById('regular-share-tab');
    if (regularTab) {
        const tab = new bootstrap.Tab(regularTab);
        tab.show();
    }
    
    // Show modal
    modal.show();
    
    // Load regular QR code
    loadRegularQR(slug);
    loadShareSettings(slug);
}

// =============================================================================
// WHETHER THE MIXTAPE IS SHARED (owner only)
// =============================================================================

const sharingUrl = (slug) => `/mixtapes/sharing/${encodeURIComponent(slug)}`;

function formatShareTime(iso) {
    // The server's times have no zone: they are read as local time, as they were written
    return new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });
}

function describeShare(state) {
    if (state.shared && !state.until) {
        return 'Shared: anyone with the link can play it.';
    }
    if (state.shared) {
        return `Shared until ${formatShareTime(state.until)}. After that, listeners with the link see that it is no longer shared.`;
    }
    if (state.reason === 'expired') {
        return `Not shared: it was shared until ${formatShareTime(state.until)}. Listeners with the link see that it is no longer shared.`;
    }
    return 'Not shared: listeners with the link see that it is no longer shared.';
}

/**
 * Shows the state in the modal, on the mixtape's card on the browse page, and in the notice
 * on the player page
 */
function showShareState(slug, state) {
    const status = document.getElementById('share-status');
    const apply = document.getElementById('share-apply');
    const withdraw = document.getElementById('share-withdraw');
    if (status) status.textContent = describeShare(state);
    if (apply) apply.textContent = state.shared ? 'Change' : 'Share again';
    if (withdraw) withdraw.hidden = !state.shared;
    showCardSharing(state.shared);

    document.querySelectorAll(`.share-badge[data-slug="${CSS.escape(slug)}"]`).forEach(badge => {
        badge.hidden = state.shared && !state.until;
        badge.classList.toggle('text-warning', !state.shared);
        badge.classList.toggle('text-muted', state.shared);
        const icon = document.createElement('i');
        icon.className = `bi ${state.shared ? 'bi-clock-history' : 'bi-eye-slash'} me-1`;
        badge.replaceChildren(icon, state.shared
            ? `Shared until ${formatShareTime(state.until)}`
            : 'Not shared');
    });

    if (state.shared) {
        document.getElementById('not-shared-notice')?.remove();
    }
}

async function loadShareSettings(slug) {
    const box = document.getElementById('share-settings');
    if (!box) return;  // A listener: the page has no settings
    box.hidden = true;
    try {
        const response = await fetch(sharingUrl(slug));
        if (!response.ok) return;
        const state = await response.json();
        if (slug !== currentModalSlug) return;  // Another mixtape was opened meanwhile
        showShareState(slug, state);
        box.hidden = false;
    } catch (error) {
        console.warn('Failed to load whether the mixtape is shared:', error);
    }
}

async function changeSharing(term) {
    const slug = currentModalSlug;
    const buttons = [document.getElementById('share-apply'), document.getElementById('share-withdraw')];
    buttons.forEach(button => { if (button) button.disabled = true; });
    try {
        const response = await fetch(sharingUrl(slug), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ term }),
        });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        showShareState(slug, await response.json());
    } catch (error) {
        console.error('Failed to change whether the mixtape is shared:', error);
        showError('Could not change whether the mixtape is shared');
    } finally {
        buttons.forEach(button => { if (button) button.disabled = false; });
    }
}

function setupShareSettings() {
    document.getElementById('share-apply')?.addEventListener('click', () => {
        changeSharing(document.getElementById('share-term')?.value || 'forever');
    });
    document.getElementById('share-withdraw')?.addEventListener('click', () => {
        changeSharing(null);
    });
}

/**
 * Load regular share QR code
 */
function loadRegularQR(slug) {
    const qrImg = document.getElementById('qr-code-img');
    const qrLoading = document.getElementById('qr-loading');
    const qrError = document.getElementById('qr-error');
    const qrInstructions = document.getElementById('qr-instructions');
    
    if (!qrImg) return;
    
    // Reset state
    qrImg.style.display = 'none';
    if (qrLoading) qrLoading.style.display = 'block';
    if (qrError) qrError.style.display = 'none';
    if (qrInstructions) qrInstructions.style.display = 'none';
    
    // Build QR URL
    const qrUrl = `/qr/${encodeURIComponent(slug)}.png?size=400&logo=true&type=share`;
    
    // Load QR code image
    const img = new Image();
    
    img.onload = () => {
        qrImg.src = qrUrl;
        qrImg.style.display = 'block';
        if (qrLoading) qrLoading.style.display = 'none';
        if (qrInstructions) qrInstructions.style.display = 'block';
    };
    
    img.onerror = () => {
        if (qrLoading) qrLoading.style.display = 'none';
        if (qrError) {
            qrError.style.display = 'block';
            const errorMsg = qrError.querySelector('#qr-error-message');
            if (errorMsg) {
                errorMsg.textContent = 'Failed to generate QR code. Please try again.';
            }
        }
    };
    
    img.src = qrUrl;
}

/**
 * Setup modal controls (tabs, buttons, etc.)
 */
function setupModalControls(modal, getSlugFn) {
    // Tab switching
    const regularTab = document.getElementById('regular-share-tab');
    const giftTab = document.getElementById('gift-share-tab');
    
    if (regularTab) {
        regularTab.addEventListener('shown.bs.tab', () => {
            currentShareMode = 'regular';
            const slug = getCurrentSlug(getSlugFn);
            if (slug) loadRegularQR(slug);
        });
    }
    
    if (giftTab) {
        giftTab.addEventListener('shown.bs.tab', () => {
            currentShareMode = 'gift';
            showGiftConfigForm();
        });
    }

    setupEmbedTab(getSlugFn);
    setupJCardTab(() => getCurrentSlug(getSlugFn), () => giftSettings.creator_name);
    setupFooter();
    
    // Gift form controls
    setupGiftFormControls();
    
    // Action buttons
    const downloadBtn = document.getElementById('qr-download-btn');
    if (downloadBtn) {
        downloadBtn.addEventListener('click', async () => {
            const slug = getCurrentSlug(getSlugFn);
            if (slug) {
                await downloadQRCode(slug, currentShareMode);
            }
        });
    }
    
    const shareMenuBtn = document.getElementById('qr-native-share-btn');
    if (shareMenuBtn && typeof navigator.share === 'function') {
        shareMenuBtn.hidden = false;
        shareMenuBtn.addEventListener('click', async () => {
            const slug = getCurrentSlug(getSlugFn);
            if (slug) {
                await openShareMenu(slug, currentShareMode);
            }
        });
    }

    const copyLinkBtn = document.getElementById('qr-copy-link-btn');
    if (copyLinkBtn) {
        copyLinkBtn.addEventListener('click', async () => {
            const slug = getCurrentSlug(getSlugFn);
            if (slug) {
                await copyShareLink(slug, currentShareMode);
            }
        });
    }
}

/**
 * Copy Link and Download QR belong to the Share and Gift tabs; the others have a button of their own
 */
function setupFooter() {
    const footer = document.getElementById('share-footer');
    document.querySelectorAll('#shareModeTabs [data-bs-toggle="pill"]').forEach(tab => {
        tab.addEventListener('shown.bs.tab', () => {
            if (footer) footer.hidden = ['embed-share-tab', 'j-card-share-tab'].includes(tab.id);
        });
    });
}

/**
 * Setup gift form controls
 */
function setupGiftFormControls() {
    // Preview button
    const previewBtn = document.getElementById('preview-gift-style');
    if (previewBtn) {
        previewBtn.addEventListener('click', () => {
            const style = getSelectedGiftStyle();
            openGiftPreview(style);
        });
    }
    
    // Generate gift QR button
    const generateBtn = document.getElementById('generate-gift-qr');
    if (generateBtn) {
        generateBtn.addEventListener('click', async () => {
            await generateGiftQR();
        });
    }
    
    // Edit gift settings button
    const editBtn = document.getElementById('edit-gift-settings');
    if (editBtn) {
        editBtn.addEventListener('click', () => {
            showGiftConfigForm();
        });
    }
}

/**
 * Show gift configuration form
 */
function showGiftConfigForm() {
    const configForm = document.getElementById('gift-config-form');
    const qrDisplay = document.getElementById('gift-qr-display');
    
    if (configForm) {
        configForm.style.display = 'block';
        
        // Populate with saved settings
        const nameInput = document.getElementById('gift-creator-name-modal');
        if (nameInput) nameInput.value = giftSettings.creator_name;
        
        const styleRadio = document.getElementById(`style-${giftSettings.unwrap_style}-modal`);
        if (styleRadio) styleRadio.checked = true;

    }
    
    if (qrDisplay) {
        qrDisplay.style.display = 'none';
    }
}

/**
 * Get selected gift style from form
 */
function getSelectedGiftStyle() {
    const selected = document.querySelector('input[name="gift-style-modal"]:checked');
    return selected ? selected.value : 'playful';
}

/**
 * The names and the note of the gift form, as the gift page reads them from its link.
 * The QR code in the dialog, the downloaded one and the copied link all carry these.
 */
function giftParams() {
    const params = new URLSearchParams();
    const fields = { to: 'gift-receiver-name-modal', note: 'gift-note-modal', from: 'gift-creator-name-modal' };
    for (const [key, id] of Object.entries(fields)) {
        const value = document.getElementById(id)?.value.trim();
        if (value) params.append(key, value);
    }
    return params;
}

/**
 * Open gift preview window
 */
function openGiftPreview(style) {
    const previewUrl = `/static/mockups/mockup-${style}.html`;
    
    const width = 600;
    const height = 700;
    const left = (screen.width - width) / 2;
    const top = (screen.height - height) / 2;
    
    window.open(
        previewUrl,
        'GiftFlowPreview',
        `width=${width},height=${height},left=${left},top=${top},resizable=yes,scrollbars=yes`
    );
}

/**
 * Generate gift QR code
 */
async function generateGiftQR() {
    const slug = currentModalSlug;
    if (!slug) return;
    
    // Get form values
    const nameInput = document.getElementById('gift-creator-name-modal');
    const receiverInput = document.getElementById('gift-receiver-name-modal');
    const noteInput = document.getElementById('gift-note-modal');
    const style = getSelectedGiftStyle();
    const saveDefaultsCheckbox = document.getElementById('save-gift-defaults-modal');
    
    // Update settings (storing for QR generation and copy link)
    giftSettings.creator_name = nameInput ? nameInput.value.trim() : '';
    giftSettings.receiver_name = receiverInput ? receiverInput.value.trim() : '';
    giftSettings.gift_note = noteInput ? noteInput.value.trim() : '';
    giftSettings.unwrap_style = style;
    
    // Save defaults if requested: the creator name and the unwrap style, not the receiver or the note
    if (saveDefaultsCheckbox && saveDefaultsCheckbox.checked) {
        await saveGiftPreferences();
        saveDefaultsCheckbox.checked = false; // Reset checkbox
    }
    
    // Show QR display area
    const configForm = document.getElementById('gift-config-form');
    const qrDisplay = document.getElementById('gift-qr-display');
    const giftQrLoading = document.getElementById('gift-qr-loading');
    const giftQrImg = document.getElementById('gift-qr-code-img');
    const giftInfo = document.getElementById('gift-info');
    const giftEditLink = document.getElementById('gift-edit-link');
    
    if (configForm) configForm.style.display = 'none';
    if (qrDisplay) qrDisplay.style.display = 'block';
    if (giftQrLoading) giftQrLoading.style.display = 'block';
    if (giftQrImg) giftQrImg.style.display = 'none';
    if (giftInfo) giftInfo.style.display = 'none';
    if (giftEditLink) giftEditLink.style.display = 'none';
    
    const params = giftParams();
    const urlType = style === 'elegant' ? 'gift-elegant' : 'gift-playful';
    const baseQrUrl = `/qr/${encodeURIComponent(slug)}.png?size=400&logo=true&type=${urlType}`;
    
    // Add gift parameters to QR URL
    const qrUrl = params.toString() ? `${baseQrUrl}&${params.toString()}` : baseQrUrl;
    
    // Load QR code image
    const img = new Image();
    
    img.onload = () => {
        if (giftQrImg) {
            giftQrImg.src = qrUrl;
            giftQrImg.style.display = 'block';
        }
        if (giftQrLoading) giftQrLoading.style.display = 'none';
        
        // Show gift info
        if (giftInfo) {
            const fromDisplay = document.getElementById('gift-from-display');
            const toDisplay = document.getElementById('gift-to-display');
            const styleDisplay = document.getElementById('gift-style-display');
            
            if (fromDisplay) fromDisplay.textContent = giftSettings.creator_name || 'Anonymous';
            if (toDisplay) toDisplay.textContent = giftSettings.receiver_name || '(not specified)';
            if (styleDisplay) {
                const emoji = style === 'elegant' ? '✨' : '🎉';
                const label = style.charAt(0).toUpperCase() + style.slice(1);
                styleDisplay.textContent = `${emoji} ${label}`;
            }
            
            giftInfo.style.display = 'block';
        }
        
        if (giftEditLink) giftEditLink.style.display = 'block';
    };
    
    img.onerror = () => {
        if (giftQrLoading) giftQrLoading.style.display = 'none';
        showError('Failed to generate gift QR code');
    };
    
    img.src = qrUrl;
}

/**
 * Get current slug from modal context
 */
function getCurrentSlug(getSlugFn) {
    if (currentModalSlug) {
        return currentModalSlug;
    }
    
    if (getSlugFn) {
        try {
            const slug = getSlugFn();
            if (slug) return slug;
        } catch (e) {
            console.warn('getSlug function error:', e);
        }
    }
    
    return getSlugFromButton(null, null);
}

/**
 * Download QR code (regular or gift)
 */
async function downloadQRCode(slug, mode) {
    const downloadBtn = document.getElementById('qr-download-btn');
    
    if (!downloadBtn) return;
    
    const originalHTML = downloadBtn.innerHTML;
    downloadBtn.disabled = true;
    downloadBtn.innerHTML = '<i class="bi bi-hourglass-split me-2"></i>Generating...';
    
    try {
        const query = new URLSearchParams({ size: 800, include_cover: true, include_title: true, type: 'share' });
        if (mode === 'gift') {
            query.set('type', `gift-${getSelectedGiftStyle()}`);
            for (const [key, value] of giftParams()) query.append(key, value);
        }

        const response = await fetch(`/qr/${encodeURIComponent(slug)}/download?${query}`);
        
        if (!response.ok) {
            throw new Error('Download failed');
        }
        
        // Get filename from Content-Disposition header
        const contentDisposition = response.headers.get('Content-Disposition');
        let filename = `${slug}-qr-code.png`;
        
        if (contentDisposition) {
            const match = contentDisposition.match(/filename="?(.+)"?/);
            if (match) filename = match[1];
        }
        
        // Create blob and download
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);
        
        const message = mode === 'gift' ? 'Gift QR code downloaded!' : 'QR code downloaded successfully!';
        showToast(message, 'success');
        
    } catch (error) {
        console.error('QR download failed:', error);
        showToast('Failed to download QR code', 'danger');
    } finally {
        downloadBtn.disabled = false;
        downloadBtn.innerHTML = originalHTML;
    }
}

/**
 * The link to share: the player page, or the gift as the gift tab sets it up
 */
function shareLink(slug, mode) {
    const encodedSlug = encodeURIComponent(slug);
    if (mode === 'gift') {
        // Get current style from form (in case user changed it after generating QR)
        const currentStyle = getSelectedGiftStyle();
        const baseUrl = `${window.location.origin}/play/gift-${currentStyle}/${encodedSlug}`;
        const params = giftParams();
        return params.toString() ? `${baseUrl}?${params.toString()}` : baseUrl;
    }
    return `${window.location.origin}/play/share/${encodedSlug}`;
}

/**
 * Open the device's own share menu with the link. A chat app shows the mixtape's title and cover
 * from the page's link preview.
 */
async function openShareMenu(slug, mode) {
    try {
        await navigator.share({ url: shareLink(slug, mode) });
    } catch (error) {
        // Closing the menu without choosing an app is no error
        if (error.name === 'AbortError') return;
        console.warn('Share menu failed:', error);
        showToast('Could not open the share menu. Copy the link instead', 'danger');
    }
}

/**
 * Copy share link to clipboard
 */
async function copyShareLink(slug, mode) {
    const message = mode === 'gift' ? 'Gift link copied to clipboard!' : 'Link copied to clipboard!';
    await copyText(shareLink(slug, mode), message, 'Failed to copy link');
}

/**
 * Copies text to the clipboard, with a fallback for older browsers, and says so in a toast
 */
export async function copyText(text, message, failure) {
    try {
        await navigator.clipboard.writeText(text);
        showToast(message, 'success');
    } catch (error) {
        const textarea = document.createElement('textarea');
        textarea.value = text;
        textarea.style.position = 'fixed';
        textarea.style.opacity = '0';
        document.body.appendChild(textarea);
        textarea.select();

        // execCommand says false, rather than throwing, when it couldn't copy
        let copied = false;
        try {
            copied = document.execCommand('copy');
        } catch (e) {
            copied = false;
        }
        showToast(copied ? message : failure, copied ? 'success' : 'danger');

        document.body.removeChild(textarea);
    }
}

// =============================================================================
// EMBED: the code for another site's page
// =============================================================================

function embedUrl(slug) {
    return `${window.location.origin}/play/embed/${encodeURIComponent(slug)}`;
}

/**
 * The <iframe> another site puts in its page to show the embedded player
 */
export function embedCode(slug) {
    return `<iframe src="${embedUrl(slug)}" title="Mixtape player" width="100%" height="420" `
        + `style="border: 0; border-radius: 12px;" loading="lazy"></iframe>`;
}

function setupEmbedTab(getSlugFn) {
    const tab = document.getElementById('embed-share-tab');
    const code = document.getElementById('embed-code');
    const preview = document.getElementById('embed-preview');
    if (!tab || !code) return;

    tab.addEventListener('shown.bs.tab', () => {
        const slug = getCurrentSlug(getSlugFn);
        if (!slug) return;
        code.value = embedCode(slug);
        // Loaded only when the tab is opened; the preview plays nothing until clicked
        if (preview && preview.getAttribute('src') !== embedUrl(slug)) {
            preview.src = embedUrl(slug);
        }
    });

    // Unloaded when the tab or the dialog closes, so a preview that plays stops with it
    const unloadPreview = () => { if (preview) preview.src = 'about:blank'; };
    tab.addEventListener('hidden.bs.tab', unloadPreview);
    tab.closest('.modal')?.addEventListener('hidden.bs.modal', unloadPreview);

    document.getElementById('embed-copy-btn')?.addEventListener('click', () => {
        if (code.value) copyText(code.value, 'Embed code copied to clipboard!', 'Failed to copy code');
    });
}

/**
 * Load gift preferences from server
 */
async function loadGiftPreferences() {
    try {
        const response = await fetch('/editor/gift_preferences');
        if (response.ok) {
            const prefs = await response.json();
            
            if (prefs.creator_name) {
                giftSettings.creator_name = prefs.creator_name;
            }
            if (prefs.default_unwrap_style) {
                giftSettings.unwrap_style = prefs.default_unwrap_style;
            }
        }
    } catch (error) {
        console.warn('Failed to load gift preferences:', error);
    }
}

/**
 * Save gift preferences to server
 */
async function saveGiftPreferences() {
    try {
        const response = await fetch('/editor/gift_preferences', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                creator_name: giftSettings.creator_name,
                default_unwrap_style: giftSettings.unwrap_style
            })
        });
        
        if (response.ok) {
            showToast('Gift preferences saved!', 'success');
        }
    } catch (error) {
        console.error('Failed to save gift preferences:', error);
    }
}

/**
 * Show toast notification
 */
/**
 * Show toast notification (now uses centralized system)
 */
const showToast = showLegacyToast;

/**
 * Show error message
 */
function showError(message) {
    showToast(message, 'danger');
}

/**
 * Helper function to preload QR code (optional optimization)
 */
export function preloadQRCode(slug) {
    if (!slug) return;
    
    const img = new Image();
    img.src = `/qr/${encodeURIComponent(slug)}.png?size=400&logo=true&type=share`;
}
