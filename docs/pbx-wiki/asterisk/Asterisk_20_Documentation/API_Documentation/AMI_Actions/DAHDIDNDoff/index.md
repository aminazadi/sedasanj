---
title: DAHDIDNDoff - [chan_dahdi]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/DAHDIDNDoff/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# DAHDIDNDoff - [chan\_dahdi]

### Synopsis

Toggle DAHDI channel Do Not Disturb status OFF.

### Since

1.4.22

### Description

Equivalent to the CLI command "dahdi set dnd **channel** off".

Note

Feature only supported by analog channels.

### Syntax

```
Action: DAHDIDNDoff
ActionID: <value>
DAHDIChannel: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `DAHDIChannel` - DAHDI channel number to set DND off.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
