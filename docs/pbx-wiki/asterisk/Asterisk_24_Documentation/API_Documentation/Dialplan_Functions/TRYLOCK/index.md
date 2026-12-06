---
title: TRYLOCK() - [func_lock]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/TRYLOCK/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# TRYLOCK() - [func\_lock]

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

- [Dialplan Functions LOCK](/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/LOCK)
- [Dialplan Functions UNLOCK](/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/UNLOCK)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
