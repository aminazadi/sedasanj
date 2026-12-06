---
title: SIPpeerstatus¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/SIPpeerstatus/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SIPpeerstatus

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
