---
title: DAHDISendCallreroutingFacility()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/DAHDISendCallreroutingFacility/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DAHDISendCallreroutingFacility()

### Synopsis

Send an ISDN call rerouting/deflection facility message.

### Since

1.6.2.0

### Description

This application will send an ISDN switch specific call rerouting/deflection facility message over the current channel. Supported switches depend upon the version of libpri in use.

### Syntax

```
DAHDISendCallreroutingFacility(destination,[original,[reason]])
```

##### Arguments

- `destination` - Destination number.
- `original` - Original called number.
- `reason` - Diversion reason, if not specified defaults to 'unknown'

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
