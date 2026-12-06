---
title: SLAStation() - [app_sla]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/SLAStation/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SLAStation() - [app\_sla]

### Synopsis

Shared Line Appearance Station.

### Since

21.0.0

### Description

This application should be executed by an SLA station. The argument depends on how the call was initiated. If the phone was just taken off hook, then the argument *station* should be just the station name. If the call was initiated by pressing a line key, then the station name should be preceded by an underscore and the trunk name associated with that line button.

For example: 'station1\_line1'

On exit, this application will set the variable **SLASTATION\_STATUS** to one of the following values:

- `SLASTATION_STATUS`

  - `FAILURE`
  - `CONGESTION`
  - `SUCCESS`

### Syntax

```
SLAStation(station)
```

##### Arguments

- `station` - Station name

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
