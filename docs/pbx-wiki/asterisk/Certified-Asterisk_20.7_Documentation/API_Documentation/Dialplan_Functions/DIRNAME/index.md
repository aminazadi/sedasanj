---
title: DIRNAME()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/DIRNAME/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DIRNAME()

### Synopsis

Return the directory of a file.

### Since

16.21.0, 18.7.0, 19.0.0

### Description

Return the directory of a file, given a full file path.

Example: Directory name

```
same => n,Set(dirname=${DIRNAME(/etc/asterisk/extensions.conf)})
same => n,NoOp(${dirname}) ; outputs /etc/asterisk
```

### Syntax

```
DIRNAME(filename)
```

##### Arguments

- `filename`

### See Also

- [Dialplan Functions BASENAME](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/BASENAME)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
