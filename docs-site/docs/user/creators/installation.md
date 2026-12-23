---
icon: lucide/download
---

![Container](../../images/rocket.png){ align=right width="90" }

# Installation

How to run Mixtape Society with Docker, set it up, keep it up to date, and fix a server that won't start.

## 📦 The image {#image}

```text
ghcr.io/mark-me/mixtape-society:latest
```

The image is built for `amd64` and `arm64`, so it also runs on a Raspberry Pi with a 64-bit system. `latest` is the newest release. Each release also has these tags:

- `1`: the newest 1.x release. It never moves to 2.0, which may need the [update notes](../../developer/stability.md), so it is the tag to use if you update without reading them.
- `1.0`: the newest 1.0.x release, with fixes only.
- `1.0.0`: this release and no other; the release number without the `v`.

`latest`, `1` and `1.0` are built again every Monday, so they get the security fixes of Debian, which the image is based on, between releases. `1.0.0` stays the image it was released as.

## 🚀 Run it with Docker Compose {#run}

1. Make a folder for the app, with a `collection-data` folder in it for the app's data:

    ```bash
    mkdir -p ~/mixtape-society/collection-data
    cd ~/mixtape-society
    ```

2. The app runs as user `1000`. Give that user the data folder:

    ```bash
    sudo chown -R 1000:1000 collection-data
    ```

3. Make `docker-compose.yml`, with the path to your music on the line under `volumes`:

    ```yaml
    services:
      mixtape:
        image: ghcr.io/mark-me/mixtape-society:latest
        container_name: mixtape-society
        restart: unless-stopped
        # Only the data folder and /tmp can be written to.
        read_only: true
        tmpfs:
          - /tmp
        cap_drop:
          - ALL
        security_opt:
          - no-new-privileges:true
        ports:
          - "5000:5000"
        volumes:
          - /path/to/your/music:/music:ro
          - ./collection-data:/app/collection-data
        environment:
          - APP_ENV=production
          - PASSWORD=${PASSWORD:?Set PASSWORD in .env}
    ```

4. Make `.env` next to it, with the password you log in with:

    ```bash
    PASSWORD=a-long-password-of-your-own
    ```

5. Start the app:

    ```bash
    docker compose up -d
    ```

6. Open `http://localhost:5000` (or the server's address instead of `localhost`) and log in. The first time, the app [reads your music library](collection-management.md#indexing) before you can make mixtapes.

The user in the container must be able to read your music. Files that everyone can read, the usual case, are fine.

!!! tip "Without Compose"
    The same with `docker run`:

    ```bash
    docker run -d --name mixtape-society --restart unless-stopped \
      --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges:true \
      -p 5000:5000 \
      -v /path/to/your/music:/music:ro \
      -v ~/mixtape-society/collection-data:/app/collection-data \
      -e APP_ENV=production -e PASSWORD=a-long-password-of-your-own \
      ghcr.io/mark-me/mixtape-society:latest
    ```

## ⚙️ Settings {#settings}

Set these under `environment` in `docker-compose.yml`.

| Setting | Default | What it does |
| ------- | ------- | ------------ |
| `PASSWORD` | none | The password to log in with. Required: the app won't start without it. |
| `APP_ENV` | `development` | Set it to `production`. Otherwise the app uses its settings for development, with `dev-password` as the password when `PASSWORD` is missing. |
| `MUSIC_ROOT` | `/music` | Where the music library is inside the container. |
| `DATA_ROOT` | `/app/collection-data` | Where the app keeps its data inside the container. |
| `AUDIO_CACHE_MAX_GB` | no limit | The largest size of the [audio cache](collection-management.md#audio-cache), in gigabytes, such as `20`. |
| `WIKIPEDIA_LANGUAGE` | off | The language of Wikipedia, such as `en` or `nl`. Turns on [background from Wikipedia](editor.md#background) in the editor. |
| `LOG_LEVEL` | `INFO` | How much goes to the log: `DEBUG`, `INFO`, `WARNING` or `ERROR`. |
| `SESSION_COOKIE_SECURE` | off | Set to `1` when the app is only reached over HTTPS, so the login cookie is never sent without it. |
| `TRUSTED_PROXIES` | `0` | The number of reverse proxies in front of the app. See [below](#reverse-proxy). |

To change the password, change it in `.env` and run `docker compose up -d` again.

To use another port on your server, change the first number: `"8080:5000"` makes the app reachable at port 8080.

## 🌐 Running behind a reverse proxy {#reverse-proxy}

For listeners outside your home network, the app needs a web address with HTTPS. A reverse proxy, such as Caddy, Traefik or Nginx Proxy Manager, gives it one and passes the requests on to port 5000 of the container.

!!! warning "Tell the app about the proxy"
    Set `TRUSTED_PROXIES` to the number of proxies in front of the app, usually `1`. Without it, every visitor seems to come from the proxy, so they all share the limit of 5 login attempts a minute, and anyone can lock you out. Leave it at `0` when the app is reached directly: visitors could then make up their own address to get around the limit.

With HTTPS working, also set `SESSION_COOKIE_SECURE=1`.

A `Caddyfile` for Caddy in the same Docker network:

```text
mixtapes.example.com {
    reverse_proxy mixtape-society:5000
}
```

Labels for Traefik, added to the service in `docker-compose.yml`:

```yaml
    labels:
      - "traefik.enable=true"
      - "traefik.http.routers.mixtape.rule=Host(`mixtapes.example.com`)"
      - "traefik.http.routers.mixtape.entrypoints=websecure"
      - "traefik.http.routers.mixtape.tls.certresolver=letsencrypt"
      - "traefik.http.services.mixtape.loadbalancer.server.port=5000"
```

In Nginx Proxy Manager, add a proxy host for your domain that forwards to `mixtape-society` on port `5000`, with an SSL certificate.

## 📁 What is in the data folder {#data}

```text
collection-data/
├── collection.db        # the library database, made from your music
├── mixtapes/
│   ├── <slug>.json      # one file per mixtape
│   └── covers/          # the covers of the mixtapes
└── cache/
    ├── audio/           # tracks converted for streaming
    ├── covers/          # album covers in the sizes the app shows
    └── mixtape-covers/  # small versions of the mixtape covers
```

Only `mixtapes/` holds work of your own. The rest the app makes again when it is gone. `cache/audio/` grows with every track converted: you can limit its size, or empty it (see [The audio cache](collection-management.md#audio-cache)).

To back up your mixtapes, use **Download backup** on **My Mixtapes**: see [Backup & Export](backup.md). Copying the whole data folder works too.

## 🔄 Update {#update}

```bash
docker compose pull
docker compose up -d
```

Your data stays in the data folder. Read the [changelog](../../project/changelog.md) for what changed. From version 1.0 on, an update keeps the links you gave away, your mixtapes and backups, and your settings working: [What Stays Stable](../../developer/stability.md) lists them.

!!! warning "Upgrading from an image that ran as root"
    The container now runs as user `1000`, with a read-only file system apart from the data folder. Data written by an older image belongs to root, and the app won't start until you hand it over, once:

    ```bash
    sudo chown -R 1000:1000 ./collection-data
    ```

    For a named volume:

    ```bash
    docker run --rm --user 0 --entrypoint chown -v mixtape_data:/data ghcr.io/mark-me/mixtape-society:latest -R 1000:1000 /data
    ```

## ⚠️ When something is wrong {#troubleshooting}

The log tells most: `docker compose logs -f`.

### The app won't start

- `PASSWORD` is missing: the log says so. Set it in `.env`.
- Permission errors on `/app/collection-data`: the data folder doesn't belong to user `1000`. Run the `chown` from [Run it with Docker Compose](#run).
- The port is in use by another program: choose another port, as under [Settings](#settings).

### Music is missing

- Check that the container sees your music: `docker compose exec mixtape ls /music`.
- A folder or file that user `1000` may not read is left out. The log names each file it couldn't read.
- See [Your Music Library](collection-management.md#resync) for changes the app missed.

### Listeners can't open a link

- Open the link yourself from a phone, outside your home network. If it doesn't load, the reverse proxy or the firewall doesn't let it through.
- A link that says "This mixtape is no longer shared" is [not shared](sharing.md#withdraw) any more, or its time is over.
