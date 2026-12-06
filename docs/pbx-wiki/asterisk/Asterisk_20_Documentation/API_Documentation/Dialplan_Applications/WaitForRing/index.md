---
title: WaitForRing() - [app_waitforring]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/WaitForRing/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# WaitForRing() - [app\_waitforring]

### Synopsis

Wait for Ring Application.

### Since

0.4.0

### Description

Returns '0' after waiting at least *timeout* seconds, and only after the next ring has completed. Returns '0' on success or '-1' on hangup.

### Syntax

```
WaitForRing(timeout)
```

##### Arguments

- `timeout`

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
