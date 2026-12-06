---
title: DeadlockStart - [builtin]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AMI_Events/DeadlockStart/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DeadlockStart - [builtin]

### Synopsis

Raised when a probable deadlock has started. Delivery of this event is attempted but not guaranteed, and could fail for example if the manager itself is deadlocked.

### Since

16.29.0, 18.15.0, 19.7.0

### Syntax

```
Event: DeadlockStart
Mutex: <value>
```

##### Arguments

- `Mutex` - The mutex involved in the deadlock.

### Class

SYSTEM

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
