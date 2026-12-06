---
title: TRYLOCK()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/TRYLOCK/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# TRYLOCK()

### Synopsis

Attempt to obtain a named mutex.

### Since

1.6.0

### Description

Attempts to grab a named lock exclusively, and prevents other channels from obtaining the same lock. Returns '1' if the lock was available or '0' otherwise.

Note

If 'live\_dangerously' in 'asterisk.conf' is set to 'no', this function can only be executed from the dialplan, and not directly from external protocols.

### Syntax

```
TRYLOCK(lockname)
```

##### Arguments

- `lockname`

### See Also

- [Dialplan Functions LOCK](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/LOCK)
- [Dialplan Functions UNLOCK](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/UNLOCK)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
