---
title: WaitUntil() - [app_waituntil]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/WaitUntil/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# WaitUntil() - [app\_waituntil]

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

This documentation was generated from Asterisk branch 24 using version GIT
