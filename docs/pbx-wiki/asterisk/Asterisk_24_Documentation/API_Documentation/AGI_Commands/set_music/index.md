---
title: SET MUSIC¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AGI_Commands/set_music/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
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

- [Dialplan Applications AGI](/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
