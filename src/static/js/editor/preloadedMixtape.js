// static/js/editor/preloadedMixtape.js
// Reads the mixtape the editor opens with from the JSON block editor.html writes, into
// window.PRELOADED_MIXTAPE, where the editor's modules look for it. It used to be an inline
// script, which the Content-Security-Policy does not allow. index.js imports this module first,
// so it has run before any other module reads the mixtape.
const block = document.getElementById("preloaded-mixtape");
window.PRELOADED_MIXTAPE = block ? JSON.parse(block.textContent) : undefined;
