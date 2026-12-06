---
title: SLATrunk() - [app_sla]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/SLATrunk/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SLATrunk() - [app\_sla]

### Synopsis

Shared Line Appearance Trunk.

### Since

21.0.0

### Description

This application should be executed by an SLA trunk on an inbound call. The channel calling this application should correspond to the SLA trunk with the name *trunk* that is being passed as an argument.

On exit, this application will set the variable **SLATRUNK\_STATUS** to one of the following values:

- `SLATRUNK_STATUS`

  - `FAILURE`
  - `SUCCESS`
  - `UNANSWERED`
  - `RINGTIMEOUT`

### Syntax

```
SLATrunk(trunk,[options])
```

##### Arguments

- `trunk` - Trunk name
- `options`

  - `M(class)` - Play back the specified MOH *class* instead of ringing

    - `class` **required**

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
