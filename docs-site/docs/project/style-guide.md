---
icon: lucide/pen-line
---

# Docs Style Guide

How the documentation of Mixtape Society is written. It holds for everyone who changes the docs, people and AI assistants alike. The pages written before this guide don't all keep it yet; they are brought in line page by page.

## Who reads what

| Part | Reader | What they want |
| ---- | ------ | -------------- |
| `user/creators` | The owner, who installs the app and makes mixtapes | To get something done in the app, or to fix something |
| `user/recipients` | A listener who got a link, often on a phone, often opened from the help button in the player | To play the mixtape; they know nothing about servers |
| `development` | Someone changing the code | Why the parts are as they are, and where to look |
| `project` | Anyone curious where the project is going | What was decided, what's next |

Write each page for its reader. A listener's page doesn't mention Docker, Flask or the service worker.

## Say only what the app does

- Check every claim against the code or a test before writing it. If you can't find it, don't write it.
- Describe the app as it is now. No "currently", no "may be added later", no "coming soon": plans belong in the [roadmap](roadmap.md) or the [ideas](ideas/ideas.md).
- When a change alters what the app does, search the docs for the old behaviour (`grep -rn` over `docs-site/docs` and the README) and fix every place.
- Examples must work: a link has the real format (`/play/share/summer-vibes`), a command runs as written.

## One place for each fact

Every fact has one home page where it is explained in full. Other pages say it in a sentence and link there.

- How sharing works: [Sharing Mixtapes](../user/creators/sharing.md). The FAQs answer in two or three sentences and link to it.
- Choices and what they rule out: [Decisions](decisions.md).
- How a part of the code works: its page under `development`, which links to the code rather than copying it.

Before adding a section, look whether its subject already has a home. Two full explanations drift apart, and one of them ends up wrong.

## Tone

- Plain and direct. Address the reader as "you".
- Short sentences. One idea per sentence.
- No marketing: not "perfect", "seamless", "beautifully", "powerful", "simply"; no exclamation marks. Say what something does, and let the reader decide whether it is great.
- No filler before the point ("It's worth noting that", "In order to").
- Name the reason when it helps the reader decide or understand, in one sentence.
- English, spelled as the app's own text spells it (American: "color", "favorite").

## Words for the app

- Use the words the app shows. Buttons, tabs and menu items in **bold**, exactly as on screen: **Download for offline**, **Share**, **Stop sharing**.
- Keys in bold, joined with a plus: **Ctrl** + **Enter**.
- One word per thing, the same everywhere: "mixtape" (not playlist), "listener" for whoever gets the link, "owner" or "you" for whoever runs the app, "share link" or "link" for `/play/share/<slug>`. Older pages say "recipient" for a listener; new text says "listener".
- Code, paths, routes and settings in backticks: `MUSIC_ROOT`, `/play/share/<slug>`.

## Structure of a page

- Front matter with an icon, then the page title (`#`), then one or two sentences saying what the page is for.
- Headings say what the reader wants to do or know: "Stop sharing, or share for a while", not "Withdrawal functionality".
- An emoji at the start of a `##` heading is the site's look; none in `###` headings, body text or lists.
- Steps the reader takes are a numbered list, one action per step. Options or facts without an order are a bulleted list.
- A table where the reader compares things along the same lines; not for a single row or for prose.
- Keep pages short enough to read. A guide over a few hundred lines is probably two subjects.

### Bold

Bold is for names on screen and, rarely, the one term a paragraph is about. Don't start lines with bold labels that stand in for a sentence or a heading:

```markdown
<!-- Not this -->
**Why?** Protects the creator's music library.

**For now:**

- Use WiFi when possible

<!-- But this -->
The tracks stay on the creator's server, so the music library isn't copied.
```

If the label names a part of the page, make it a heading. If it introduces a list, write the sentence that introduces it.

### Admonitions

Use them sparingly, so they are still read:

- `!!! warning` for what can lose data, give away privacy or cost money.
- `!!! tip` for a shortcut most readers won't find by themselves.
- `!!! note` or `!!! info` for a side remark that would break the flow.

At most one or two per section. A page where every paragraph is a box has no boxes.

### Section ids for the app's help

The help buttons in the app link to sections by id, set after the heading: `### Stop sharing, or share for a while {#withdraw}`. The ids are listed in `HELP_TOPICS` in `src/routes/help.py`.

- Never remove or rename an id the app links to; a heading can be reworded freely.
- Give a section an id when the app should link to it, and add it to `HELP_TOPICS`.
- `tests/test_help.py` checks that every topic points at a page and an id that exist.

## Images and links

- Screenshots go in `docs-site/docs/user/images/screenshot`, and must show the app as it is now. Replace a screenshot when the screen changes.
- Every image needs alt text that says what it shows.
- Link between pages with relative links to the `.md` file: `[Sharing](../user/creators/sharing.md#withdraw)`.
- The help is served from within the app and must work without the internet: no images, scripts or fonts from elsewhere. `tests/test_docs.py` checks it.

## Developer docs

- Explain what the code can't: why it is built this way, how the parts fit together, what to keep in mind when changing it.
- Point to the code by path and name (`share_state()` in `mixtape_manager/sharing.py`) rather than copying it. A copied function goes out of date with the next change; a short snippet is fine when the shape of something matters, such as a JSON field.
- The docstrings are the reference for each function. Pull them in with `:::` rather than writing them out again.
- Name the tests that cover a part, so a reader knows where to check a change.
- Link to the [decision](decisions.md) behind a design, when there is one.

## Changelog

Every change a user notices gets one entry in the [changelog](changelog.md), under **Unreleased**, in **Added**, **Changed** or **Fixed**.

- Write it for the owner and the listeners: what they can do now, or what works now, in a sentence or two.
- Not how it was built; that is in the pull request.
- A change only to docs, tests or CI gets no entry.
- In **Fixed**, put it under the heading of the part of the app it is about: Player, Sharing & gifts, Editor & search, Casting & Android, Offline & the installed app, or Installation. A new part gets a heading of its own.
- At a release, **Unreleased** becomes the new version, and the version before it goes into a collapsed `??? note "What changed in vX"` block under its heading and date, as the older ones are.

## Before a pull request

- Build the docs strictly, from a copy without `docs-site/.cache` (the cache hides warnings):

    ```bash
    cd docs-site
    uv run python -m zensical build --strict
    ```

- Run `uv run python -m pytest tests/test_docs.py tests/test_help.py`.
- Read the page as its reader would: does it answer what they came for, and is every claim true?
