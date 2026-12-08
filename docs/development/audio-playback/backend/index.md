---
icon: lucide/server
---

# Backend (Streaming)

How the server streams audio: serving files safely, seeking through range requests, and transcoding to smaller qualities with a cache.

- **[Audio Streaming](audio-streaming.md)**: Path validation, MIME types, file serving and the public player page
- **[Range Requests](range-requests.md)**: Byte ranges for seeking, in the browser and on Chromecast
- **[Quality & Caching](quality-caching.md)**: Quality levels clients can ask for, and the transcoded files kept for them
- **[Server Cache System](server-cache-system.md)**: Converting large lossless files to MP3 streams
