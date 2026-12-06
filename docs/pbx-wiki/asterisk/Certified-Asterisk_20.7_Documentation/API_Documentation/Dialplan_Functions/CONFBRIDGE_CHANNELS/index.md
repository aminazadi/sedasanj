---
title: CONFBRIDGE_CHANNELS()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/CONFBRIDGE_CHANNELS/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CONFBRIDGE\_CHANNELS()

### Synopsis

Get a list of channels in a ConfBridge conference.

### Since

16.26.0, 18.12.0, 19.4.0

### Description

This function returns a comma-separated list of channels in a ConfBridge conference, optionally filtered by a type of participant.

### Syntax

```
CONFBRIDGE_CHANNELS(type,conf)
```

##### Arguments

- `type` - What conference information is requested.

  - `admins` - Get the number of admin users in the conference.
  - `marked` - Get the number of marked users in the conference.
  - `parties` - Get the number of total users in the conference.
  - `active` - Get the number of active users in the conference.
  - `waiting` - Get the number of waiting users in the conference.
- `conf` - The name of the conference being referenced.

### See Also

- [Dialplan Functions CONFBRIDGE\_INFO](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/CONFBRIDGE_INFO)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
