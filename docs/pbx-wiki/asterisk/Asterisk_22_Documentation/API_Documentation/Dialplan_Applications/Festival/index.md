---
title: Festival() - [app_festival]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/Festival/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Festival() - [app\_festival]

### Synopsis

Say text to the user.

### Since

0.2.0

### Description

Connect to Festival, send the argument, get back the waveform, play it to the user, allowing any given interrupt keys to immediately terminate and return the value, or 'any' to allow any number back (useful in dialplan).

### Syntax

```
Festival(text,[intkeys])
```

##### Arguments

- `text`
- `intkeys`

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
