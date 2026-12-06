---
title: SIPshowpeer¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/SIPshowpeer/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SIPshowpeer

### Synopsis

show SIP peer (text format).

### Since

1.2.0

### Description

Show one SIP peer with details on current status.

### Syntax

```
Action: SIPshowpeer
ActionID: <value>
Peer: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Peer` - The peer name you want to check.

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
