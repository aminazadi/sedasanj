---
title: ConfKick()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/ConfKick/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ConfKick()

### Synopsis

Kicks channel(s) from the requested ConfBridge.

### Since

16.19.0, 18.5.0, 19.0.0

### Description

Kicks the requested channel(s) from a conference bridge.

- `CONFKICKSTATUS`

  - `FAILURE` - Could not kick any users with the provided arguments.
  - `SUCCESS` - Successfully kicked users from specified conference bridge.

### Syntax

```
ConfKick(conference,[channel])
```

##### Arguments

- `conference`
- `channel` - The channel to kick, 'all' to kick all users, or 'participants' to kick all non-admin participants. Default is all.

### See Also

- [Dialplan Applications ConfBridge](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/ConfBridge)
- [Dialplan Functions CONFBRIDGE](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/CONFBRIDGE)
- [Dialplan Functions CONFBRIDGE\_INFO](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/CONFBRIDGE_INFO)
- [Dialplan Functions CONFBRIDGE\_CHANNELS](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/CONFBRIDGE_CHANNELS)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
