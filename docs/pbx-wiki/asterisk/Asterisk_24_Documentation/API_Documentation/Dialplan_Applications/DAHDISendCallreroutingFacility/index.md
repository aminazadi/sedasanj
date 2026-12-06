---
title: DAHDISendCallreroutingFacility() - [chan_dahdi]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/DAHDISendCallreroutingFacility/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DAHDISendCallreroutingFacility() - [chan\_dahdi]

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

This documentation was generated from Asterisk branch 24 using version GIT
