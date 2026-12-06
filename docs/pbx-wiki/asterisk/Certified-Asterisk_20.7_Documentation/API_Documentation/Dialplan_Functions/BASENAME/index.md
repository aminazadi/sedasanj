---
title: BASENAME()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/BASENAME/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# BASENAME()

### Synopsis

Return the name of a file.

### Since

16.21.0, 18.7.0, 19.0.0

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

- [Dialplan Functions DIRNAME](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/DIRNAME)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
