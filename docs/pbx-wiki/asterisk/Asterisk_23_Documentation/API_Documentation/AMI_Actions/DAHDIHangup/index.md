---
title: DAHDIHangup - [chan_dahdi]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AMI_Actions/DAHDIHangup/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DAHDIHangup - [chan\_dahdi]

### Synopsis

Hangup DAHDI Channel.

### Since

1.4.22

### Description

Simulate an on-hook event by the user connected to the channel.

Note

Valid only for analog channels.

### Syntax

```
Action: DAHDIHangup
ActionID: <value>
DAHDIChannel: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `DAHDIChannel` - DAHDI channel number to hangup.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
