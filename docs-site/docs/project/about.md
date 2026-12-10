---
icon: lucide/info
title: About Mixtape Society
description: The story, goals and contributors behind the self‑hosted Mixtape Society web app.
author: Mark Zwart
extra:
  css_class: about-page
---

![Mixtape Society Logo](../images/logo.png){ align=right width="90" }

# About Mixtape Society

Mixtape Society is a self-hosted web application that lets you create, manage, and share personalized music mixtapes from your own music library. Inspired by the nostalgia of cassette tapes, it brings a modern twist: drag-and-drop editing, custom covers, and public share links for easy listening without accounts or apps.

## 🥅 Project Goals

- **Privacy-First**: Everything runs on your hardware—no cloud uploads, no tracking.
- **Simplicity**: Easy to set up and use, even for non-techies.
- **Nostalgia Meets Modern**: Recreate the joy of mixtapes with features like themes and browser-based streaming.
- **Open Source**: Free and open for contributions, under the [MIT License](https://mit-license.org/).

## 🧔🏼‍♂️ Who Built This?

Hi, I'm Mark Zwart (e.g., mark-me on GitHub), a Dutch developer and music enthusiast based in The Netherlands. I created Mixtape Society because I wanted a simple way to share curated playlists from my personal collection without relying on big streaming services.

If you'd like to connect:

- GitHub: [github.com/mark-me](https://github.com/mark-me)

## 🤖 Made with an AI Assistant {#ai}

Much of the code, tests and documentation of Mixtape Society is written with Claude, an AI assistant by Anthropic, working in this repository. I decide what is built and how, and every change comes as a pull request that I merge myself, after the tests, browser tests and security scans have run on it. AI makes mistakes, and so do I: the documentation has had claims the app didn't keep, which is why it is being checked against the app before 1.0. If you find something wrong, please [open an issue](https://github.com/mark-me/mixtape-society/issues). How this works is decision [D14](decisions.md#d14).

## 🙌 Acknowledgements

Mixtape Society leverages several fantastic open-source libraries and tools. A big thank you to the developers and communities behind these projects.

### Python & Backend

- **[Flask](https://flask.palletsprojects.com/)** – Web framework that powers everything
- **[Jinja2](https://jinja.palletsprojects.com/)** – Templating engine used for dynamic HTML rendering in all pages.
- **[Flask-CORS](https://flask-cors.readthedocs.io/)** – Simple cross-origin resource sharing
- **[Flask-Limiter](https://flask-limiter.readthedocs.io/)** – Rate limiting for the login route
- **[Flask-Login](https://flask-login.readthedocs.io/)** – Session management
- **[FFmpeg](https://ffmpeg.org/)** - Transcoding audio quality
- **[Audio Cassette Simulation](https://github.com/AARomanov1985/Audio-Cassette-Simulation)** by Aleksandr Romanov – The TDK D90 tape sound of cassette mode
- **[Gunicorn](https://gunicorn.org/)** – Production WSGI server
- **[Pillow](https://python-pillow.org/)** – Image processing for uploaded covers and OpenGraph image generation
- **[python-dotenv](https://github.com/theskumar/python-dotenv)** – Easy .env file support
- **[python-json-logger](https://github.com/madzak/python-json-logger)** – Structured logging
- **[TinyTag](https://github.com/devsnd/tinytag)** – Fast and lightweight audio metadata reading
- **[Watchdog](https://github.com/gorakhargosh/watchdog)** – File system events for auto-reindexing the music library
- **[SQLite](https://www.sqlite.org/)** – Embedded, zero-configuration database that stores the music library index and makes instant search possible.

### Documentation

- **[Zensical](https://zensical.org/)** – Static site generator and theme for this documentation
- **[mkdocstrings](https://mkdocstrings.github.io/)** – Auto-generated API docs from code
- **[Mermaid](https://mermaid.js.org/)** – Diagrams

### Frontend & Design

- **[Cassette Tape SVG Vector](https://www.svgrepo.com/svg/485308/cassette-tape)** by [flat-icon-design](https://www.svgrepo.com/author/flat-icon-design/)- Favicon is based on this
- **[Bootstrap 5](https://getbootstrap.com/)** – The entire responsive UI, cards, buttons, modals, and grid system
- **[Bootstrap Icons](https://icons.getbootstrap.com/)** – All the lovely icons you see everywhere
- **[Sortable.js](https://sortablejs.github.io/Sortable/)** – Drag-and-drop reordering in the editor
- **[Vibrant.js](https://jariz.github.io/vibrant.js/)** – Extract prominent colors from an image.

## ⚖️ License

Mixtape Society is released under the [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT). Feel free to fork, modify, and share—but remember, users are responsible for their own music content (no copyrighted media is included or distributed).

## 👥🔧 Get Involved

- Report issues or suggest features on [GitHub Issues](https://github.com/mark-me/mixtape-society/issues).
- Star the repo if you like it!

Thanks for checking out Mixtape Society—happy mixtaping! 🎧
