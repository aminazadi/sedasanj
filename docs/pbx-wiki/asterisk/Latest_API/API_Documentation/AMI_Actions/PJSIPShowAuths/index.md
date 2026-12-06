---
title: PJSIPShowAuths - [res_pjsip]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/AMI_Actions/PJSIPShowAuths/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIPShowAuths - [res\_pjsip]

### Synopsis

Lists PJSIP Auths.

### Since

16.0.0

### Description

Provides a listing of all Auths. For each Auth an 'AuthList' event is raised that contains relevant attributes and status information. Once all auths have been listed an 'AuthListComplete' event is issued.

### Syntax

```
Action: PJSIPShowAuths
```

##### Arguments

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
