---
icon: lucide/server
---

# Backend (Streaming)

How the server streams audio: serving files safely, seeking through range requests, and transcoding to smaller qualities with a cache.

- **[Audio Streaming](audio-streaming.md)**: Which files may be streamed, and how a track is sent
- **[Range Requests](range-requests.md)**: Byte ranges for seeking, in the browser and on Chromecast
- **[Quality & Caching](quality-caching.md)**: The qualities the player can ask for, and which file each gets
- **[Server Cache System](server-cache-system.md)**: Making and storing the versions of tracks the server sends
