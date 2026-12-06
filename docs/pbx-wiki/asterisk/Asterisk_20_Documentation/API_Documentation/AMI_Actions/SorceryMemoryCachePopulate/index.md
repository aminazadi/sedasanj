---
title: SorceryMemoryCachePopulate - [res_sorcery_memory_cache]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/SorceryMemoryCachePopulate/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# SorceryMemoryCachePopulate - [res\_sorcery\_memory\_cache]

### Synopsis

Expire all objects from a memory cache and populate it with all objects from the backend.

### Since

13.7.0

### Description

Expires all objects from a memory cache and populate it with all objects from the backend.

### Syntax

```
Action: SorceryMemoryCachePopulate
ActionID: <value>
Cache: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Cache` - The name of the cache to populate.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
