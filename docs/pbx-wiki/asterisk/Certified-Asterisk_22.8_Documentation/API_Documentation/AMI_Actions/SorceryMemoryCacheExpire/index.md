---
title: SorceryMemoryCacheExpire¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/SorceryMemoryCacheExpire/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SorceryMemoryCacheExpire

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
