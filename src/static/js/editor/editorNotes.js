// static/js/editor/editorNotes.js
import { playlist } from "./playlist.js";
import { renderLinerNotes } from "../common/linerNotes.js";
import { canLookUp, openBackgroundInfo } from "./backgroundInfo.js";

const { EasyMDE } = window;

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
 * The liner notes as the player will show them, with the track references (#1, #2-4) taken
 * from the playlist as it is now. Every preview in the editor uses this.
 *
 * @param {string} notes – The liner notes as written.
 * @returns {string} Safe HTML.
 */
function renderNotes(notes) {
    return renderLinerNotes(notes, playlist);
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

    // The pre-loaded notes as the initial value; none for a new mixtape
    const initialValue = preloadNotes ?? "";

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
            // Only when the owner turned it on in the settings
            ...(canLookUp() ? [tool("background", openBackgroundInfo, "wikipedia", "Background from Wikipedia")] : []),
            "|",
            tool("preview", EasyMDE.togglePreview, "eye", "Toggle Preview", true),
            tool("side-by-side", EasyMDE.toggleSideBySide, "layout-split", "Toggle Side by Side", true),
            tool("fullscreen", EasyMDE.toggleFullScreen, "arrows-fullscreen", "Toggle Fullscreen", true),
            "|",
            tool("guide", "https://www.markdownguide.org/basic-syntax/", "question-circle", "Markdown Guide", true),
        ],
        previewRender: renderNotes
    });

    // -----------------------------------------------------------------
    // Sync the *Preview* tab when the user switches to it.
    // -----------------------------------------------------------------
    const previewPane = document.getElementById("markdown-preview");
    const previewTab = document.getElementById("preview-tab");
    previewTab.addEventListener("shown.bs.tab", () => {
        previewPane.innerHTML = renderNotes(easyMDE.value());
    });

    // CodeMirror draws nothing while its tab is hidden, as it is when the notes are filled in, so
    // the field would stay empty until a click. Draw it once either tab around it is shown.
    ["notes-tab", "write-tab"].forEach((id) => {
        document.getElementById(id)?.addEventListener("shown.bs.tab", () => easyMDE.codemirror.refresh());
    });

    // Keep the preview live while the user types (if the preview tab is active).
    easyMDE.codemirror.on("change", () => {
        if (document.querySelector('#preview-tab.active')) {
            previewPane.innerHTML = renderNotes(easyMDE.value());
        }
    });

    // -----------------------------------------------------------------
    // If the caller supplied notes *after* construction, inject them now.
    // (Usually this branch won’t run because we already gave the notes as
    // `initialValue`, but it’s kept for completeness.)
    // -----------------------------------------------------------------
    if (preloadNotes) {
        easyMDE.value(preloadNotes);
    }
}
