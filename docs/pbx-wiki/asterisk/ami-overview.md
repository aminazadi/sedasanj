---
title: "Asterisk Manager Interface (AMI) Overview"
source: "https://docs.asterisk.org/Configuration/Interfaces/Asterisk-Management-Interface/"
system: "asterisk"
component: "Interfaces"
version: "all"
kind: "concept"
tags: [ami, manager, tcp, events, actions]
last_verified: "2026-12-05"
---

# Asterisk Manager Interface (AMI) Overview

AMI is a TCP-based (default port 5038) client/server protocol for managing and
monitoring Asterisk. It is the primary way external applications (like FreePBX,
Issabel, or custom controllers) observe and control the PBX.

## Connection

- Enable in `manager.conf`:

```
[general]
enabled = yes
port = 5038
bindaddr = 0.0.0.0

[admin]
secret = <strong-secret>
deny = 0.0.0.0/0.0.0.0
permit = 127.0.0.1/255.255.255.0
read = all
write = all
```

- Clients authenticate with `Login` action, then receive an event stream.
- Always restrict `permit` to trusted hosts; AMI grants full control.

## Core concepts

- **Actions**: commands sent by client (Originate, Hangup, Redirect, ...).
- **Events**: async notifications (Newchannel, Hangup, Dial, Bridge, ...).
- **Read/Write permissions**: per-user ACLs on action/event classes.

## Common actions

- `Login`, `Logoff`
- `Originate` — place a call
- `Hangup`, `Redirect`, `Atxfer`, `BlindTransfer`
- `CoreShowChannels`, `Status`
- `GetVar` / `SetVar`
- `MixMonitor` control is via dialplan or ARI; AMI can `StopMixMonitor`.

## Common events for recording/monitoring

- `Newchannel`, `Hangup`, `DialBegin`, `DialEnd`
- `BridgeCreate`, `BridgeEnter`, `BridgeLeave`
- `MixMonitorStart`, `MixMonitorStop`
- `Cdr` (if CEL/CDR enabled)

## Security

- Never expose AMI to the public internet.
- Use strong secrets; rotate periodically.
- Prefer AMI over SSH for automation; prefer ARI for new app development.

## Official references

- https://docs.asterisk.org/Configuration/Interfaces/Asterisk-Management-Interface/
- https://docs.asterisk.org/Latest_API/API_Documentation/ (AMI Actions/Events)
