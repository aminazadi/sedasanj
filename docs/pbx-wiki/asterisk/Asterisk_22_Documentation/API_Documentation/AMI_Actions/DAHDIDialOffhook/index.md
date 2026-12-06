---
title: DAHDIDialOffhook - [chan_dahdi]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AMI_Actions/DAHDIDialOffhook/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DAHDIDialOffhook - [chan\_dahdi]

### Synopsis

Dial over DAHDI channel while offhook.

### Since

1.4.22

### Description

Generate DTMF control frames to the bridged peer.

### Syntax

```
Action: DAHDIDialOffhook
ActionID: <value>
DAHDIChannel: <value>
Number: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `DAHDIChannel` - DAHDI channel number to dial digits.
- `Number` - Digits to dial.

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
