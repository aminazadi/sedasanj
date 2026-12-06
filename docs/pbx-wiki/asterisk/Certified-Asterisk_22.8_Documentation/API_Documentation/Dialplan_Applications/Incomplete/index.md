---
title: Incomplete()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Incomplete/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Incomplete()

### Synopsis

Returns AST\_PBX\_INCOMPLETE value.

### Since

13.8.0

### Description

Signals the PBX routines that the previous matched extension is incomplete and that further input should be allowed before matching can be considered to be complete. Can be used within a pattern match when certain criteria warrants a longer match.

### Syntax

```
Incomplete([n])
```

##### Arguments

- `n` - If specified, then Incomplete will not attempt to answer the channel first.

  Note

  Most channel types need to be in Answer state in order to receive DTMF.

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
