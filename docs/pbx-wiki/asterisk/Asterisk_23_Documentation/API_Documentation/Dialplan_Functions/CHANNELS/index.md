---
title: CHANNELS() - [func_channel]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/CHANNELS/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CHANNELS() - [func\_channel]

### Synopsis

Gets the list of channels, optionally filtering by a regular expression.

### Since

1.6.1.0

### Description

Gets the list of channels, optionally filtering by a *regular\_expression*. If no argument is provided, all known channels are returned. The *regular\_expression* must correspond to the POSIX.2 specification, as shown in *regex(7)*. The list returned will be space-delimited.

### Syntax

```
CHANNELS(regular_expression)
```

##### Arguments

- `regular_expression`

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
