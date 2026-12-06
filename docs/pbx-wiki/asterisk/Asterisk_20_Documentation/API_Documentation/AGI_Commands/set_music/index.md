---
title: SET MUSIC¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AGI_Commands/set_music/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# SET MUSIC

### Synopsis

Enable/Disable Music on hold generator

### Since

0.5.0

### Description

Enables/Disables the music on hold generator. If *class* is not specified, then the 'default' music on hold class will be used. This generator will be stopped automatically when playing a file.

Always returns '0'.

### Syntax

```
SET MUSIC BOOLEAN CLASS
```

##### Arguments

- `boolean`

  - `on`
  - `off`
- `class`

### See Also

- [Dialplan Applications AGI](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
