---
title: "Issabel Overview"
source: "https://ccmanual.issabel.com/en"
system: "issabel"
component: "root"
version: "all"
kind: "concept"
tags: [issabel, pbx, asterisk, contact-center, rocky-linux]
last_verified: "2026-12-05"
---

# Issabel Overview

Issabel is an Asterisk-based PBX distribution (successor of Elastix) plus a
Contact Center module. It runs on Rocky Linux 8 (Issabel 5) and uses the same
FreePBX-style web GUI for PBX configuration.

## Components

- **Issabel PBX**: Asterisk + FreePBX-compatible GUI (extensions, trunks, routes,
  IVR, queues, ring groups).
- **Issabel Contact Center**: agent console, queues, reports, templates, digital
  channels (WebRTC, Telegram, chat).
- **Issabel API**: REST API for extensions, ring groups, queues, trunks, IVR, etc.

## Key points

- Extensions should be WebRTC type when used with Contact Center.
- Requires valid SSL cert + domain for WebRTC agent console.
- Demo limits to 2 agents.

## Installation (high level)

```
yum install issabel-contact-center
service fop2 restart
```

## Official references

- https://www.issabel.com/
- https://ccmanual.issabel.com/en
- https://ccmanual.issabel.com/en/installation/contact-center-module-installation.html
