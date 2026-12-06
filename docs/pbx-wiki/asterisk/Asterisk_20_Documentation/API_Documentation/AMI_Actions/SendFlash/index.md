---
title: SendFlash - [app_senddtmf]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/SendFlash/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# SendFlash - [app\_senddtmf]

### Synopsis

Send a hook flash on a specific channel.

### Since

20.3.0, 18.18.0

### Description

Sends a hook flash on the specified channel.

### Syntax

```
Action: SendFlash
ActionID: <value>
Channel: <value>
[Receive: <value>]
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Channel` - Channel name to send hook flash to.
- `Receive` - Emulate receiving a hook flash on this channel instead of sending it out.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
