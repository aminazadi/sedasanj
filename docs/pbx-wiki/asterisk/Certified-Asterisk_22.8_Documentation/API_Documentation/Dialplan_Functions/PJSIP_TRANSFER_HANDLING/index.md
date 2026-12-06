---
title: PJSIP_TRANSFER_HANDLING()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/PJSIP_TRANSFER_HANDLING/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIP\_TRANSFER\_HANDLING()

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
