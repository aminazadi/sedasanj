---
title: SorceryMemoryCachePopulate¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/AMI_Actions/SorceryMemoryCachePopulate/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SorceryMemoryCachePopulate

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

This documentation was generated from Asterisk branch 21 using version GIT
