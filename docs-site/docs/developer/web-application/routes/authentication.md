---
icon: lucide/lock
---

# Authentication

![Authentication](../../../images/authentication.png){ align=right width="90" }

How the owner logs in: the `authenticator` blueprint in `src/routes/authentication.py`, registered at `/auth`, and the helpers in `src/auth.py`. There is one owner with one password and no accounts ([D1](../../../project/decisions.md#d1)); listeners need no login for a shared mixtape ([D7](../../../project/decisions.md#d7)).

## 🔑 Logging in and out {#login}

| Route | What it does |
| ----- | ------------ |
| `POST /auth/login` | Compares the form field `password` with `PASSWORD` in constant time (`password_matches`). If it matches, it sets `session["authenticated"] = True`; if not, it flashes "Invalid password". Either way it redirects to `/`. At most 5 attempts a minute per visitor |
| `GET /auth/logout` | Removes the flag from the session and redirects to `/` |

The login form is on the landing page, `landing.html`, which `/` shows to a visitor who isn't logged in. The limit is kept in memory, per visitor address; behind a reverse proxy that address comes from `X-Forwarded-For` only when `TRUSTED_PROXIES` is set (see [Configuration](../../configuration.md#settings)).

## 🛡️ Protecting a route {#protecting}

- `check_auth()` is true when the session has the flag.
- `@require_auth` sends a visitor without it to the landing page.
- The session cookie is signed with a key from `derive_session_key()`: an HMAC of the password with the random key in `DATA_ROOT/session_key`, which is made at the first start and readable by its owner only. A cookie therefore says nothing about the password, and changing the password logs everyone out.

The other checks on every request, such as refusing a change from another site, are on [Flask App Structure](../flask-app.md).

## 🧪 Tests {#tests}

`tests/test_auth.py`: the right password and anything else, the derived key and its file, and the app refusing to start without a password. `tests/test_security.py`: the session cookie stays on this site. `tests/test_streaming_access.py`: behind a proxy each visitor has a login limit of their own. `tests/test_routes.py`: the owner's pages and the maintenance routes ask for a login.

## 🔌 API {#api}

### ::: src.routes.authentication

### ::: src.auth
