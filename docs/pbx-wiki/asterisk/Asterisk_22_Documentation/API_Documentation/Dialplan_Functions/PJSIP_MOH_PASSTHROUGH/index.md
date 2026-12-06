---
title: PJSIP_MOH_PASSTHROUGH() - [chan_pjsip]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/PJSIP_MOH_PASSTHROUGH/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIP\_MOH\_PASSTHROUGH() - [chan\_pjsip]

### Synopsis

Get or change the on-hold behavior for a SIP call.

### Since

13.30.0, 16.7.0, 17.1.0

### Description

When read, returns the current moh passthrough mode

When written, sets the current moh passthrough mode

If *yes*, on-hold re-INVITEs are sent. If *no*, music on hold is generated.

This function can be used to override the moh\_passthrough configuration option

### Syntax

```
PJSIP_MOH_PASSTHROUGH()
```

##### Arguments

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
