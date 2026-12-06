---
title: SIPqualifypeer¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/SIPqualifypeer/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SIPqualifypeer

### Synopsis

Qualify SIP peers.

### Since

1.6.1.0

### Description

Qualify a SIP peer.

### Syntax

```
Action: SIPqualifypeer
ActionID: <value>
Peer: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Peer` - The peer name you want to qualify.

### See Also

- [AMI Events SIPQualifyPeerDone](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Events/SIPQualifyPeerDone)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
