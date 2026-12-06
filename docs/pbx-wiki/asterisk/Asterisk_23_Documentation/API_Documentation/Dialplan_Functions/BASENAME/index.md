---
title: BASENAME() - [func_env]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/BASENAME/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# BASENAME() - [func\_env]

### Synopsis

Return the name of a file.

### Since

16.21.0, 18.7.0

### Description

Return the base file name, given a full file path.

Example: Directory name

```
same => n,Set(basename=${BASENAME(/etc/asterisk/extensions.conf)})
same => n,NoOp(${basename}) ; outputs extensions.conf
```

### Syntax

```
BASENAME(filename)
```

##### Arguments

- `filename`

### See Also

- [Dialplan Functions DIRNAME](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/DIRNAME)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
