---
title: LOCK() - [func_lock]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/LOCK/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# LOCK() - [func\_lock]

### Synopsis

Attempt to obtain a named mutex.

### Since

1.6.0

### Description

Attempts to grab a named lock exclusively, and prevents other channels from obtaining the same lock. LOCK will wait for the lock to become available. Returns '1' if the lock was obtained or '0' on error.

Note

To avoid the possibility of a deadlock, LOCK will only attempt to obtain the lock for 3 seconds if the channel already has another lock.

Note

If 'live\_dangerously' in 'asterisk.conf' is set to 'no', this function can only be executed from the dialplan, and not directly from external protocols.

### Syntax

```
LOCK(lockname)
```

##### Arguments

- `lockname`

### See Also

- [Dialplan Functions TRYLOCK](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/TRYLOCK)
- [Dialplan Functions UNLOCK](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/UNLOCK)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
