---
title: SorceryMemoryCacheStale - [res_sorcery_memory_cache]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/SorceryMemoryCacheStale/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# SorceryMemoryCacheStale - [res\_sorcery\_memory\_cache]

### Synopsis

Marks ALL objects in a sorcery memory cache as stale.

### Since

13.5.0

### Description

Marks ALL objects in a sorcery memory cache as stale.

### Syntax

```
Action: SorceryMemoryCacheStale
ActionID: <value>
Cache: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Cache` - The name of the cache to mark all object as stale in.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
