---
title: WaitUntil()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/WaitUntil/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# WaitUntil()

### Synopsis

Wait (sleep) until the current time is the given epoch.

### Since

1.6.0

### Description

Waits until the given *epoch*.

Sets **WAITUNTILSTATUS** to one of the following values:

- `WAITUNTILSTATUS`

  - `OK` - Wait succeeded.
  - `FAILURE` - Invalid argument.
  - `HANGUP` - Channel hungup before time elapsed.
  - `PAST` - Time specified had already past.

### Syntax

```
WaitUntil(epoch)
```

##### Arguments

- `epoch`

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
