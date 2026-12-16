# Single-flight checks on a shared POSIX workspace

The optional lease tool is a **guard**, not a timer. A scheduler can call it once per 15-minute slot. Point every invocation at the same trusted checkout on the same filesystem. Separate runners with independent filesystems do not share this lock.

1. Supply one stable slot key, for example `20261216T081500Z`. Launch `python tools/lease.py hold SLOT` as a foreground process and keep its session open. Only start a worker after the first JSON line says `"phase": "running"`; retain the returned `run_id`. Exit 3 means **skip**, not queue. Any other startup error also means do not start.
2. Keep the lease through authoring, render, measurement, review and any authorized publication. The holder owns a nonblocking exclusive lock; a separate guard serializes atomic marker updates. A heartbeat is diagnostic, not authority to steal a long job. No age-based takeover is performed.
3. From another session, use `python tools/lease.py finish SLOT TOKEN`, with the original key and run ID. Append `--failed` for an unsuccessful job. Wait for the holder process to exit. A stale token cannot close a newer job. The most recent 96 acquired keys are retained to block ordinary replays. A skipped tick creates no backlog.
4. If the holder disappears, an unresolved running marker remains. Inspect the original job and any detached children first. Only after confirming they are gone, use `python tools/lease.py recover SLOT TOKEN`. This marks the orphan failed and refuses recovery while the lock is live. Wait for the next tick rather than launching a catch-up job.

The files `<checkout>.run.lock`, `<checkout>.run.guard` and `<checkout>.run.json` live **beside**, not inside, the checkout. Do not replace or remove a live lock file. Do not commit markers or logs. The token guards against accidental stale writes, not malicious users with write access. The scheduler must not schedule multiple computers against separate clones.
