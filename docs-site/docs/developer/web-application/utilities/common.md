---
icon: lucide/package
---

# Common

![modules](../../../images/abstract.png){ align=right width="90" }

`src/common/logging.py` holds what any part of the app may import without pulling in Flask or the logging setup: `Logger`, a protocol with `debug`, `info`, `warning`, `error` and `exception`, and `NullLogger`, which does nothing. A class takes a `Logger | None` and uses `NullLogger` when it gets none, so `musiclib`, `mixtape_manager` and `audio_cache` can run in a test without logging set up. The logger the app hands them is made in [Utilities](utilities.md#logging).

## 🔌 API {#api}

### ::: src.common.logging
