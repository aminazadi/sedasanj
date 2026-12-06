---
title: SLAStation()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/SLAStation/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SLAStation()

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
