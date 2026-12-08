// static/js/editor/editorNotes.js
import { playlist } from "./playlist.js";
import { renderTrackReferences } from "./utils.js";

const { EasyMDE, DOMPurify, marked } = window;

export let easyMDE;

/**
 * A toolbar button of EasyMDE with a Bootstrap icon, in place of its Font Awesome one.
 *
 * @param {string} name – EasyMDE's name for the button.
 * @param {Function|string} action – What it does, or the page it opens.
 * @param {string} icon – The Bootstrap icon, without "bi-".
 * @param {string} title – Its tooltip.
 * @param {boolean} noDisable – Stays usable in preview, as EasyMDE's own button does.
 */
function tool(name, action, icon, title, noDisable = false) {
    return { name, action, className: `bi bi-${icon}`, title, noDisable };
}


/**
 * Initialise the EasyMDE markdown editor.
 *
 * @param {string|null} preloadNotes – If supplied, the editor will be pre‑filled
 *                                     with these notes (used when editing a mixtape).
 */
export function initEditorNotes(preloadNotes = null) {
    // -----------------------------------------------------------------
    // If an EasyMDE instance already exists, just update its content.
    // -----------------------------------------------------------------
    if (easyMDE) {
        if (preloadNotes) easyMDE.value(preloadNotes);
        return;
    }

    const textarea = document.getElementById("liner-notes");

    // Use the pre‑loaded notes as the *initial* value.
    // Fall back to the generic global (used for a brand‑new mixtape).
    const initialValue = preloadNotes ?? window.PRELOADED_LINER_NOTES ?? "";

    easyMDE = new EasyMDE({
        element: textarea,
        initialValue,
        spellChecker: false,
        // EasyMDE would load Font Awesome from maxcdn.bootstrapcdn.com for its toolbar, which the
        // Content-Security-Policy does not allow; the buttons use the app's Bootstrap Icons.
        autoDownloadFontAwesome: false,
        toolbar: [
            tool("bold", EasyMDE.toggleBold, "type-bold", "Bold"),
            tool("italic", EasyMDE.toggleItalic, "type-italic", "Italic"),
            tool("heading", EasyMDE.toggleHeadingSmaller, "type-h1", "Heading"),
            "|",
            tool("quote", EasyMDE.toggleBlockquote, "quote", "Quote"),
            tool("unordered-list", EasyMDE.toggleUnorderedList, "list-ul", "Generic List"),
            tool("ordered-list", EasyMDE.toggleOrderedList, "list-ol", "Numbered List"),
            "|",
            tool("link", EasyMDE.drawLink, "link-45deg", "Create Link"),
            tool("image", EasyMDE.drawImage, "image", "Insert Image"),
            "|",
            tool("preview", EasyMDE.togglePreview, "eye", "Toggle Preview", true),
            tool("side-by-side", EasyMDE.toggleSideBySide, "layout-split", "Toggle Side by Side", true),
            tool("fullscreen", EasyMDE.toggleFullScreen, "arrows-fullscreen", "Toggle Fullscreen", true),
            "|",
            tool("guide", "https://www.markdownguide.org/basic-syntax/", "question-circle", "Markdown Guide", true),
        ],
        previewRender: plain => DOMPurify.sanitize(marked.parse(plain))
    });

    // -----------------------------------------------------------------
    // Sync the *Preview* tab when the user switches to it.
    // -----------------------------------------------------------------
    const previewPane = document.getElementById("markdown-preview");
    const previewTab = document.getElementById("preview-tab");
    previewTab.addEventListener("shown.bs.tab", () => {
        previewPane.innerHTML = DOMPurify.sanitize(marked.parse(easyMDE.value()));
    });

    // Keep the preview live while the user types (if the preview tab is active).
    easyMDE.codemirror.on("change", () => {
        if (document.querySelector('#preview-tab.active')) {
            const html = marked.parse(easyMDE.value());
            previewPane.innerHTML = DOMPurify.sanitize(html);
        }
    });

    // -----------------------------------------------------------------
    // Custom renderer – expands #1, #2‑4, etc. using the current playlist.
    // -----------------------------------------------------------------
    easyMDE.options.previewRender = (plain, preview) => {
        const processed = renderTrackReferences(plain, playlist);
        preview.innerHTML = DOMPurify.sanitize(marked.parse(processed));
        return preview;
    };

    // -----------------------------------------------------------------
    // If the caller supplied notes *after* construction, inject them now.
    // (Usually this branch won’t run because we already gave the notes as
    // `initialValue`, but it’s kept for completeness.)
    // -----------------------------------------------------------------
    if (preloadNotes) {
        easyMDE.value(preloadNotes);
    }
}
