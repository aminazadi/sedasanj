---
title: WaitForRing()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/WaitForRing/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# WaitForRing()

### Synopsis

Wait for Ring Application.

### Description

Returns '0' after waiting at least *timeout* seconds, and only after the next ring has completed. Returns '0' on success or '-1' on hangup.

### Syntax

```
WaitForRing(timeout)
```

##### Arguments

- `timeout`

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
