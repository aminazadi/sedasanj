---
title: SorceryMemoryCacheStale¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/AMI_Actions/SorceryMemoryCacheStale/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SorceryMemoryCacheStale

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

This documentation was generated from Asterisk branch 21 using version GIT
