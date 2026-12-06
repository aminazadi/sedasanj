---
title: PJSIP_TRANSFER_HANDLING() - [chan_pjsip]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/PJSIP_TRANSFER_HANDLING/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIP\_TRANSFER\_HANDLING() - [chan\_pjsip]

### Synopsis

Set how transfers are handled for a PJSIP channel.

### Since

22.3.0, 21.8.0, 20.13.0

### Description

When written, sets the transferhandling behavior

### Syntax

```
PJSIP_TRANSFER_HANDLING([mode])
```

##### Arguments

- `mode` - How transfers are handled for a PJSIP channel. Default is 'core'.

  - `core` - Asterisk will handle attended and blind transfers.
  - `ari-only` - Asterisk will generate ARI events on incoming SIP REFER.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
