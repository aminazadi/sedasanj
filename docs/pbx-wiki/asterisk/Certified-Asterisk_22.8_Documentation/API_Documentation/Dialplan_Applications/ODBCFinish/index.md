---
title: ODBCFinish()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/ODBCFinish/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ODBCFinish()

### Synopsis

Clear the resultset of a sucessful multirow query.

### Since

1.6.0

### Description

For queries which are marked as mode=multirow, this will clear any remaining rows of the specified resultset.

### Syntax

```
ODBCFinish(result-id)
```

##### Arguments

- `result-id`

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
