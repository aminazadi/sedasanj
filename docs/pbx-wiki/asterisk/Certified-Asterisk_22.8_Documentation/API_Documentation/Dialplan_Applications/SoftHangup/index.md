---
title: SoftHangup()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/SoftHangup/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SoftHangup()

### Synopsis

Hangs up the requested channel.

### Since

0.4.0

### Description

Hangs up the requested channel. If there are no channels to hangup, the application will report it.

### Syntax

```
SoftHangup(Technology/Resource,[options])
```

##### Arguments

- `Technology/Resource`
- `options`

  - `a` - Hang up all channels on a specified device instead of a single resource

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
