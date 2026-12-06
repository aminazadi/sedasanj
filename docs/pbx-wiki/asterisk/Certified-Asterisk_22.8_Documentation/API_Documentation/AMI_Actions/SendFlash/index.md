---
title: SendFlash¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/SendFlash/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SendFlash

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
