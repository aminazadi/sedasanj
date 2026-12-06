---
title: DAHDIDNDon - [chan_dahdi]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AMI_Actions/DAHDIDNDon/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DAHDIDNDon - [chan\_dahdi]

### Synopsis

Toggle DAHDI channel Do Not Disturb status ON.

### Since

1.4.22

### Description

Equivalent to the CLI command "dahdi set dnd **channel** on".

Note

Feature only supported by analog channels.

### Syntax

```
Action: DAHDIDNDon
ActionID: <value>
DAHDIChannel: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `DAHDIChannel` - DAHDI channel number to set DND on.

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
