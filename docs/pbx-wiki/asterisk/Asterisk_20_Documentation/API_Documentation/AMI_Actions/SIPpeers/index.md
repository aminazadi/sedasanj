---
title: SIPpeers - [chan_sip]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/SIPpeers/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# SIPpeers - [chan\_sip]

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

This documentation was generated from Asterisk branch 20 using version GIT
