---
title: PJSIP_MOH_PASSTHROUGH()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/PJSIP_MOH_PASSTHROUGH/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIP\_MOH\_PASSTHROUGH()

### Synopsis

Get or change the on-hold behavior for a SIP call.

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
