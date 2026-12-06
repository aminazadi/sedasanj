---
title: "Recording Pipeline Overview"
source: "https://docs.asterisk.org/Configuration/Applications/"
system: "asterisk"
component: "Configuration"
version: "all"
kind: "concept"
tags: [recording, mixmonitor, monitor, audio, cdr, cel]
last_verified: "2026-12-05"
related: ["../shared/recording-best-practices.md"]
---

# Recording Pipeline Overview

Asterisk offers several mechanisms for recording calls. This page summarizes the
main approaches and when to use each. For exact option syntax, see the official
docs linked at the bottom.

## Mechanisms

### 1. `MixMonitor()` (recommended for most use cases)

Mixes the audio of both sides of a bridge into a single file. Can start/stop
mid-call and supports post-processing via a command executed when recording ends.

```
MixMonitor(filename, options, command)
```

- Records in real time to `filename` (format inferred from extension: wav, gsm, ulaw, ...).
- `b` option: only record when bridge exists.
- `a` option: append to existing file.
- `v(x)` / `V(x)`: adjust receive/transmit volume.
- `command`: shell command run after recording completes (receives `${MIXMONITOR_FILENAME}`).

Typical dialplan:

```
exten => _X.,1,NoOp(Inbound call)
 same => n,MixMonitor(/var/spool/asterisk/monitor/${UNIQUEID}.wav,b)
 same => n,Dial(PJSIP/100)
 same => n,Hangup()
```

### 2. `Monitor()` (legacy)

Records each leg to separate files (`in`/`out`) and mixes them after the call.
Older, less flexible than MixMonitor; prefer MixMonitor for new setups.

```
Monitor(format, basefilename, options)
```

### 3. Channel (native) recording via ARI

ARI exposes `POST /channels/{id}/record` to start/stop recording on a channel
or bridge. Useful for applications controlling calls externally.

### 4. Automatic recording via `automixmon`

`features.conf` `automixmon` feature code lets a party toggle recording mid-call.

## File naming & storage

- Default spool: `/var/spool/asterisk/monitor/`.
- Use `${UNIQUEID}` or `${CDR(uniqueid)}` for unique names.
- Ensure the `asterisk` user can write to the target directory.
- For large deployments, move files off the PBX via the MixMonitor `command`
  or a post-call script (rsync/scp) to avoid filling the disk.

## Permissions & lifecycle

- Recording starts when the application runs and stops on hangup (or explicit stop).
- `StopMixMonitor()` stops recording without ending the call.
- Always handle cleanup of partial files on failed calls.

## Post-processing

Common pipeline: record → move to storage → transcode (e.g. to mp3) →
index in DB → notify. SedaSanj's recuploader module follows this pattern.

## See also

- Asterisk docs: Applications → MixMonitor, Monitor
- `shared/recording-best-practices.md`
- AMI events: `MixMonitorStart`, `MixMonitorStop`, `MonitorStart`, `MonitorStop`

## Official references

- https://docs.asterisk.org/Configuration/Applications/MixMonitor/
- https://docs.asterisk.org/Configuration/Applications/Monitor/
- https://docs.asterisk.org/Configuration/Applications/StopMixMonitor/
