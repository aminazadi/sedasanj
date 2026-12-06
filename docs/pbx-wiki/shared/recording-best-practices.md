---
title: "Recording Best Practices"
source: "https://docs.asterisk.org/"
system: "shared"
component: "recording"
version: "all"
kind: "concept"
tags: [recording, storage, retention, compliance, security]
last_verified: "2026-12-05"
---

# Recording Best Practices

## Storage

- Keep recordings on a separate volume from the OS/PBX.
- Use a consistent naming scheme including timestamp + unique id + direction.
- Rotate/move files off the PBX promptly (post-call script) to avoid disk fill.

## Formats

- `wav` (PCM) for quality; `wav49`/`gsm` for space; mp3 for long-term storage.
- Transcode after the call, not during, to avoid CPU load on the PBX.

## Compliance & privacy

- Announce recording to callers where required by law.
- Restrict access to recordings (file permissions, authenticated download).
- Define retention policy and automated deletion.
- Never log recording contents or credentials.

## Monitoring

- Alert on disk usage of the spool directory.
- Track MixMonitorStart/Stop events via AMI to detect stuck recordings.
- Verify post-processing completed (checksum/DB row presence).

## Integration with SedaSanj

The recuploader module picks up completed recordings, uploads them to the
platform, and removes local copies after verified upload. Hook into
MixMonitor's completion command or AMI events rather than polling.
