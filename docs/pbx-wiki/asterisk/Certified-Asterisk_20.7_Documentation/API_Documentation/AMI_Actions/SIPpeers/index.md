---
title: SIPpeers¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/SIPpeers/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SIPpeers

### Synopsis

List SIP peers (text format).

### Since

1.2.0

### Description

Lists SIP peers in text format with details on current status. 'Peerlist' will follow as separate events, followed by a final event called 'PeerlistComplete'.

### Syntax

```
Action: SIPpeers
ActionID: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
