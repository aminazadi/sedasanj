---
title: DAHDITransfer - [chan_dahdi]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/AMI_Actions/DAHDITransfer/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DAHDITransfer - [chan\_dahdi]

### Synopsis

Transfer DAHDI Channel.

### Since

1.4.22

### Description

Simulate a flash hook event by the user connected to the channel.

Note

Valid only for analog channels.

### Syntax

```
Action: DAHDITransfer
ActionID: <value>
DAHDIChannel: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `DAHDIChannel` - DAHDI channel number to transfer.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
