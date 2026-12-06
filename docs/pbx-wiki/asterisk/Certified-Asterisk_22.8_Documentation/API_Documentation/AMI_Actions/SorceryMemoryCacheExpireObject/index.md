---
title: SorceryMemoryCacheExpireObject¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/SorceryMemoryCacheExpireObject/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SorceryMemoryCacheExpireObject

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
