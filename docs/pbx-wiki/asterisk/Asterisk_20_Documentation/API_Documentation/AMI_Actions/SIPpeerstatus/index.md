---
title: SIPpeerstatus - [chan_sip]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/SIPpeerstatus/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# SIPpeerstatus - [chan\_sip]

### Synopsis

Show the status of one or all of the sip peers.

### Since

11.0.0

### Description

Retrieves the status of one or all of the sip peers. If no peer name is specified, status for all of the sip peers will be retrieved.

### Syntax

```
Action: SIPpeerstatus
ActionID: <value>
[Peer: <value>]
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Peer` - The peer name you want to check.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
