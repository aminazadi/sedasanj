---
title: SorceryMemoryCacheExpire - [res_sorcery_memory_cache]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AMI_Actions/SorceryMemoryCacheExpire/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SorceryMemoryCacheExpire - [res\_sorcery\_memory\_cache]

### Synopsis

Expire (remove) ALL objects from a sorcery memory cache.

### Since

13.5.0

### Description

Expires (removes) ALL objects from a sorcery memory cache.

### Syntax

```
Action: SorceryMemoryCacheExpire
ActionID: <value>
Cache: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Cache` - The name of the cache to expire all objects from.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
