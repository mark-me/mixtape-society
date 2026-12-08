// static/js/player/mixtapeData.js
// The mixtape the page plays: its liner notes, its tracks and the URL their audio is under.
// play_mixtape.html gives it as a JSON block, not as an inline script, as the
// Content-Security-Policy blocks inline scripts. Imported first, so the other modules find it.
const block = document.getElementById("mixtape-data");
window.__mixtapeData = block ? JSON.parse(block.textContent) : undefined;
