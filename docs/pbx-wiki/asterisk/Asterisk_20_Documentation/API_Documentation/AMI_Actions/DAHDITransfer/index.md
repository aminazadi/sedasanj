---
title: DAHDITransfer - [chan_dahdi]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/DAHDITransfer/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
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

This documentation was generated from Asterisk branch 20 using version GIT
