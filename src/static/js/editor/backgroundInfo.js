// static/js/editor/backgroundInfo.js
// Background on an artist, album or track of the mixtape, from Wikipedia, for the liner notes.
// The server asks Wikipedia, and only when the owner clicks Look up. What is added is plain text
// of the notes with a link to its source: the listener's page loads nothing from Wikipedia.
import { playlist } from "./playlist.js";

const LICENSE = "[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)";

const modalElement = document.getElementById("backgroundModal");
const subject = document.getElementById("background-subject");
const status = document.getElementById("background-status");
const articles = document.getElementById("background-articles");

// What the choices in the list stand for, in the same order
let subjects = [];
// Counts the lookups, so a late answer never shows with a later question
let lookup = 0;
let editor = null;

/** Whether the owner turned the lookup on: the page only has the dialog then. */
export function canLookUp() {
    return Boolean(modalElement);
}

/** The text as Markdown that shows it as it is: no formatting, and no "#1" for a track. */
export function asMarkdown(text) {
    return text
        .replace(/[\\`*_[\]<>#~|]/g, "\\$&")
        .replace(/^(\d+)([.)])/, "$1\\$2")
        .replace(/^([-+])/, "\\$1");
}

/** The article as a quote with its source, as Wikipedia's license asks. */
export function articleAsNotes({ title, text, url }) {
    // A round bracket in the address, as in Low_(band), would end the link
    const address = url.replaceAll("(", "%28").replaceAll(")", "%29");
    return `> ${asMarkdown(text)}\n>\n> — [${asMarkdown(title)}](${address}), Wikipedia, ${LICENSE}`;
}

/** The artists, albums and tracks of the mixtape, each once, in the order of the mixtape. */
function listSubjects() {
    const groups = { artist: new Map(), album: new Map(), track: new Map() };
    playlist.forEach(({ artist, album, track }) => {
        // The first album of an artist goes along, to tell apart artists who share a name
        if (artist && !groups.artist.has(artist)) {
            groups.artist.set(artist, { kind: "artist", artist, album });
        }
        const albumLabel = `${album} – ${artist}`;
        if (album && !groups.album.has(albumLabel)) {
            groups.album.set(albumLabel, { kind: "album", artist, album });
        }
        const trackLabel = `${track} – ${artist}`;
        if (track && !groups.track.has(trackLabel)) {
            groups.track.set(trackLabel, { kind: "track", artist, track });
        }
    });

    subjects = [];
    subject.replaceChildren();
    for (const [kind, label] of [["artist", "Artists"], ["album", "Albums"], ["track", "Tracks"]]) {
        const group = document.createElement("optgroup");
        group.label = label;
        groups[kind].forEach((names, text) => {
            group.append(new Option(text, String(subjects.length)));
            subjects.push(names);
        });
        if (group.children.length) subject.append(group);
    }
}

function addToNotes(article) {
    const { codemirror } = editor;
    const cursor = codemirror.getCursor();
    // On lines of its own, below what is on the line of the cursor
    const before = codemirror.getLine(cursor.line).trim() ? "\n\n" : "";
    const end = { line: cursor.line, ch: codemirror.getLine(cursor.line).length };
    codemirror.replaceRange(`${before}${articleAsNotes(article)}\n\n`, end);
    bootstrap.Modal.getInstance(modalElement).hide();
}

function showArticle(article) {
    const item = document.createElement("div");
    item.className = "list-group-item background-article";

    const heading = document.createElement("div");
    heading.className = "d-flex justify-content-between align-items-start gap-2";
    const link = document.createElement("a");
    link.href = article.url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.className = "fw-bold";
    link.textContent = article.title;
    const add = document.createElement("button");
    add.type = "button";
    add.className = "btn btn-sm btn-success flex-shrink-0";
    add.textContent = "Add to notes";
    add.addEventListener("click", () => addToNotes(article));
    heading.append(link, add);

    const description = document.createElement("div");
    description.className = "small text-muted";
    description.textContent = article.description;
    const text = document.createElement("p");
    text.className = "small mb-0 mt-1";
    text.textContent = article.text;

    item.append(heading, description, text);
    articles.append(item);
}

async function lookUp(event) {
    event.preventDefault();
    const names = subjects[Number(subject.value)];
    if (!names) return;

    const mine = ++lookup;
    articles.replaceChildren();
    status.textContent = "Looking it up…";
    let found = [];
    let message = "";
    try {
        const response = await fetch(`/editor/background_info?${new URLSearchParams(names)}`);
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        ({ articles: found } = await response.json());
        if (!found.length) message = "Wikipedia has nothing on this under that name.";
    } catch (error) {
        console.warn("Background lookup failed:", error);
        message = "Wikipedia doesn't answer now. Try again in a minute; your notes are as they were.";
    }
    if (mine !== lookup) return;
    status.textContent = message;
    found.forEach(showArticle);
}

/** Opens the dialog, for the notes in this EasyMDE editor. Looks nothing up yet. */
export function openBackgroundInfo(easyMDE) {
    editor = easyMDE;
    lookup++;
    articles.replaceChildren();
    listSubjects();
    status.textContent = subjects.length ? "" : "Add tracks to the mixtape first.";
    bootstrap.Modal.getOrCreateInstance(modalElement).show();
}

document.getElementById("background-form")?.addEventListener("submit", lookUp);
