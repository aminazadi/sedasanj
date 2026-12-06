---
title: DAHDIHangup¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/AMI_Actions/DAHDIHangup/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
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

This documentation was generated from Asterisk branch 21 using version GIT
