---
title: SorceryMemoryCacheExpireObject - [res_sorcery_memory_cache]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AMI_Actions/SorceryMemoryCacheExpireObject/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SorceryMemoryCacheExpireObject - [res\_sorcery\_memory\_cache]

### Synopsis

Expire (remove) an object from a sorcery memory cache.

### Since

13.5.0

### Description

Expires (removes) an object from a sorcery memory cache. If full backend caching is enabled this action is not available and will fail. In this case the SorceryMemoryCachePopulate or SorceryMemoryCacheExpire AMI actions must be used instead.

### Syntax

```
Action: SorceryMemoryCacheExpireObject
ActionID: <value>
Cache: <value>
Object: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Cache` - The name of the cache to expire the object from.
- `Object` - The name of the object to expire.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
