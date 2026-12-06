---
title: DAHDIHangup¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/DAHDIHangup/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DAHDIHangup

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
