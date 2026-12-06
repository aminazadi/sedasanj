---
title: "Asterisk REST Interface (ARI) Overview"
source: "https://docs.asterisk.org/Configuration/Interfaces/Asterisk-REST-Interface/"
system: "asterisk"
component: "Interfaces"
version: "all"
kind: "concept"
tags: [ari, rest, websocket, stasis, application]
last_verified: "2026-12-05"
---

# Asterisk REST Interface (ARI) Overview

ARI is an asynchronous REST + WebSocket API that exposes Asterisk's raw
primitives (channels, bridges, endpoints, media) to external applications. It is
the modern way to build communications apps on top of Asterisk.

## Concepts

- **Application**: a named handler registered in `ari.conf`. Channels are routed
  to it via `Stasis(appname)` in the dialplan.
- **Resources**: channels, bridges, endpoints, playbacks, recordings, sounds.
- **Events**: delivered over a WebSocket (`/ari/events?app=...&subscribeAll=true`).

## Typical flow

1. Dialplan sends channel to Stasis: `Stasis(myapp)`.
2. ARI app receives `StasisStart` event.
3. App controls the channel via REST (answer, play, record, bridge, hangup).
4. App receives further events (DTMF, playback finished, hangup).

## Recording via ARI

```
POST /channels/{channelId}/record?name=rec1&format=wav&maxDurationSeconds=3600
```

- Creates a `LiveRecording` resource.
- Stop with `DELETE /recordings/live/{name}` or `Stop` action.
- Stored under `/var/spool/asterisk/recording/` by default.

## When to use ARI vs AMI

- ARI: new application development, full control over media and call flow.
- AMI: monitoring, legacy integrations, simple originate/hangup.

## Security

- Configure users in `ari.conf` with `read_only`/write permissions.
- Serve ARI over HTTPS in production; restrict by IP.

## Official references

- https://docs.asterisk.org/Configuration/Interfaces/Asterisk-REST-Interface/
- https://docs.asterisk.org/Latest_API/API_Documentation/ (ARI endpoints)
