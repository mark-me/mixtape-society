---
icon: lucide/container
---

![Container](../images/deployment.png){ align=right width="90" }

# The Docker Image

How the image is built and how to run your own build, to try a change to the `Dockerfile` or to the app as it runs in a container. To install the app, see [Installation](../user/creators/installation.md). The settings are on [Configuration](configuration.md).

For day-to-day work on the code, run the app with uv, as [the development intro](intro.md) describes: it starts in a moment and needs no image.

## 🛠️ Build it {#build}

From the repository root:

```bash
docker build -f docker/Dockerfile -t mixtape-society:dev .
```

Two build arguments, both optional:

| Argument | Default | What it does |
| -------- | ------- | ------------ |
| `APP_VERSION` | `dev` | The version the app reports, and the one at the foot of each help page |
| `DEBIAN_UPDATES` | empty | A new value rebuilds the layer that installs the Debian updates, instead of taking it from the build cache. The workflow passes the day. |

The `Dockerfile` has four stages:

| Stage | What it makes |
| ----- | ------------- |
| `uv` | uv, at a fixed version, to copy into the next stages |
| `build` | The virtual environment with the locked dependencies, without the development tools |
| `docs` | The help: the user guide alone, built by `docs-site/build_help.py` with `--strict`, with the version at the foot of each page |
| final | Python with `ffmpeg` and the Cairo library, the virtual environment, `src/` and the help |

## 📦 What the image does {#image}

- It runs Gunicorn on port 5000 (`src.app:create_app()`), not Flask's development server.
- It runs as the user `mixtape`, uid `1000`. The uid is fixed: there are no `PUID` or `PGID` settings. A data folder from the host must belong to uid `1000`, as [Installation](../user/creators/installation.md#run) says.
- It writes only to `/app/collection-data`, a volume, which is also the default `DATA_ROOT`. The music is mounted at `/music`, the default `MUSIC_ROOT`.
- `HELP_DIR` is `/app/help`, where the docs stage put the help.
- The health check fetches `/robots.txt` every 30 seconds.

## 🚀 Run your build {#run}

With the same restrictions as `docker/docker-compose.yml`: a read-only file system apart from the data volume and `/tmp`, and no capabilities.

```bash
docker run --rm -p 5000:5000 \
  --read-only --tmpfs /tmp \
  --cap-drop ALL --security-opt no-new-privileges:true \
  -e APP_ENV=production -e PASSWORD=dev-test-password \
  -v /path/to/music:/music:ro \
  -v mixtape-dev-data:/app/collection-data \
  mixtape-society:dev
```

A named volume starts out owned by `mixtape`, so it needs no `chown`. To start again with an empty database and no mixtapes, remove it: `docker volume rm mixtape-dev-data`.

## 🔄 The published images {#published}

`.github/workflows/docker-image.yml` builds the image on a push to `test`, on a tag `v*.*.*`, and every Monday for the newest release, after the tests and the security scan pass. A merge to `master` makes no image ([D15](../project/decisions.md#d15)). It scans the image before it publishes it to `ghcr.io/mark-me/mixtape-society`, with these tags:

- `test`, for the `test` branch;
- for a tag `v1.2.3`: `1.2.3`; `1.2`, `1` and `latest` while it is the newest release of each. A patch for an older version, such as `v1.0.2` after `v1.1.0`, moves `1.0` but not `1` or `latest`. A pre-release such as `v1.3.0-rc.1` gets only `1.3.0-rc.1`;
- the short commit hash, when a push made the build.

The weekly rebuild builds the newest release again, with the Debian security fixes of that day, and moves `1.2`, `1` and `latest` to it. `1.2.3` stays the image it was released as. It runs on `master`, so it also writes the build cache that a release and the pull requests read: GitHub lets them read the cache of `master` only.

The tags are built for `amd64` and `arm64`, `test` for `amd64` only. Each platform's image is scanned before anything is published.

A release tag is built only when its commit is on `master`, so it went through a pull request.

`.github/workflows/image-scan.yml` builds the image for `amd64` on every pull request that changes more than the docs, scans it the same way, and publishes nothing. A broken build or a fixable vulnerability then shows before `test` or a release does.
