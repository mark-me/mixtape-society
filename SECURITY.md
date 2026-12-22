# Security Policy

Mixtape Society is maintained by one person in their spare time. Security reports are welcome and taken seriously; this page says which versions get fixes, how to report a vulnerability privately, and what to expect after you do.

## Supported versions

Security fixes go into the newest release of the newest major version, so please update to it before reporting. Within a major version an update keeps what you have working, see [what stays stable](https://mark-me.github.io/mixtape-society/development/stability.html).

| Version | Supported          |
| ------- | ------------------ |
| 1.x     | :white_check_mark: |
| < 1.0   | :x:                |

The Docker image `ghcr.io/mark-me/mixtape-society` of the newest release is rebuilt every Monday, so `:1`, `:1.0` and `:latest` also pick up security fixes for Debian and its packages between releases; see [the image](https://mark-me.github.io/mixtape-society/user/creators/installation.html#image).

## Reporting a vulnerability

**Please do not report a vulnerability in a public issue, discussion or pull request.**

Report it privately through GitHub: on the repository's **Security** tab choose **Report a vulnerability**, or go straight to <https://github.com/mark-me/mixtape-society/security/advisories/new>. Only the maintainer can read the report.

It helps to include:

- the version or image tag you run, and how (Docker or from source)
- what an attacker can do, and what they need first (a share link, a login, network access)
- steps to reproduce, or a proof of concept
- any fix or mitigation you have in mind

## What to expect

- An acknowledgement within a week.
- A first assessment, whether the report is accepted as a vulnerability, within two weeks.
- If it is accepted: a fix in a new release, announced in a GitHub security advisory and in the Security section of the [changelog](https://mark-me.github.io/mixtape-society/project/changelog.html). You are credited in the advisory unless you would rather not be.
- If it is declined: an explanation why, in the report.

Please give a reasonable time to release a fix before you disclose the issue publicly; the advisory is published together with the fix.

## Scope

Mixtape Society has one owner, who logs in with a password, and listeners, who need nothing but a link. Of particular interest are:

- anything that lets someone without the password reach the owner's pages, change a mixtape or the settings, or restore a backup;
- streaming or listing a file of the library that is not a track of a mixtape shared now, or reading a mixtape, its cover or its gift page after it was withdrawn;
- reading or writing files outside the music library or the data folder;
- cross-site scripting, or other ways around the Content-Security-Policy;
- getting around the limit on failed logins.

Some things follow from the design and are not vulnerabilities on their own:

- **What the owner can already do.** A logged-in owner can play every file of the library and change every mixtape.
- **What a share link gives.** Whoever has the link of a shared mixtape can play it, download it for offline listening, and pass the link on; the owner withdraws it to stop that.
- **Running without HTTPS on an untrusted network.** The app itself serves plain HTTP; put it behind a reverse proxy with HTTPS before opening it to the internet, as described in [running behind a reverse proxy](https://mark-me.github.io/mixtape-society/user/creators/installation.html#reverse-proxy).
- **Vulnerabilities in dependencies** (Python packages, Debian packages, the JavaScript and CSS libraries of the pages) that Mixtape Society does not expose. Please report those upstream. Dependency updates are tracked by Dependabot and the weekly scans.
