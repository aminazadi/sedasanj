---
title: CONFBRIDGE_INFO() - [app_confbridge]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/CONFBRIDGE_INFO/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CONFBRIDGE\_INFO() - [app\_confbridge]

### Synopsis

Get information about a ConfBridge conference.

### Since

10.0.0

### Description

This function returns a non-negative integer for valid conference names and an empty string for invalid conference names.

### Syntax

```
CONFBRIDGE_INFO(type,conf)
```

##### Arguments

- `type` - What conference information is requested.

  - `admins` - Get the number of admin users in the conference.
  - `locked` - Determine if the conference is locked. (0 or 1)
  - `marked` - Get the number of marked users in the conference.
  - `muted` - Determine if the conference is muted. (0 or 1)
  - `parties` - Get the number of users in the conference.
- `conf` - The name of the conference being referenced.

### See Also

- [Dialplan Functions CONFBRIDGE\_CHANNELS](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/CONFBRIDGE_CHANNELS)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
