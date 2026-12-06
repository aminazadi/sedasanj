---
title: DateTime()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/DateTime/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DateTime()

### Synopsis

Says a specified time in a custom format.

### Description

Say the date and time in a specified format.

### Syntax

```
DateTime([unixtime,[timezone,[format]]])
```

##### Arguments

- `unixtime` - time, in seconds since Jan 1, 1970. May be negative. Defaults to now.
- `timezone` - timezone, see */usr/share/zoneinfo* for a list. Defaults to machine default.
- `format` - a format the time is to be said in. See *voicemail.conf*. Defaults to 'ABdY "digits/at" IMp'

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
