---
title: UNLOCK()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/UNLOCK/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# UNLOCK()

### Synopsis

Unlocks a named mutex.

### Since

1.6.0

### Description

Unlocks a previously locked mutex. Returns '1' if the channel had a lock or '0' otherwise.

Note

It is generally unnecessary to unlock in a hangup routine, as any locks held are automatically freed when the channel is destroyed.

Note

If 'live\_dangerously' in 'asterisk.conf' is set to 'no', this function can only be executed from the dialplan, and not directly from external protocols.

### Syntax

```
UNLOCK(lockname)
```

##### Arguments

- `lockname`

### See Also

- [Dialplan Functions LOCK](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/LOCK)
- [Dialplan Functions TRYLOCK](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/TRYLOCK)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
