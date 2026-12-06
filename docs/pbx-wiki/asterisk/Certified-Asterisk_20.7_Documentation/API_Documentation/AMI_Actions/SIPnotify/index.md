---
title: SIPnotify¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/SIPnotify/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SIPnotify

### Synopsis

Send a SIP notify.

### Since

1.6.1.0

### Description

Sends a SIP Notify event.

All parameters for this event must be specified in the body of this request via multiple 'Variable: name=value' sequences.

### Syntax

```
Action: SIPnotify
ActionID: <value>
Channel: <value>
Variable: <value>
[Call-ID: <value>]
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Channel` - Peer to receive the notify.
- `Variable` - At least one variable pair must be specified. *name*=*value*
- `Call-ID` - When specified, SIP notity will be sent as a part of an existing dialog.

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
