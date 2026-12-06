---
title: SorceryMemoryCacheStale - [res_sorcery_memory_cache]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AMI_Actions/SorceryMemoryCacheStale/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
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

This documentation was generated from Asterisk branch 23 using version GIT
