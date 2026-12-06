---
title: TDD MODE¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AGI_Commands/tdd_mode/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# TDD MODE

### Synopsis

Toggles TDD mode (for the deaf).

### Since

0.4.0

### Description

Enable/Disable TDD transmission/reception on a channel. Returns '1' if successful, or '0' if channel is not TDD-capable.

### Syntax

```
TDD MODE BOOLEAN
```

##### Arguments

- `boolean`

  - `on`
  - `off`

### See Also

- [Dialplan Applications AGI](/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
