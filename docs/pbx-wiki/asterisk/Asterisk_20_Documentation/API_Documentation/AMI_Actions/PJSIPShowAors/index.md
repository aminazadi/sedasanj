---
title: PJSIPShowAors - [res_pjsip]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/PJSIPShowAors/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# PJSIPShowAors - [res\_pjsip]

### Synopsis

Lists PJSIP AORs.

### Since

16.0.0

### Description

Provides a listing of all AORs. For each AOR an 'AorList' event is raised that contains relevant attributes and status information. Once all aors have been listed an 'AorListComplete' event is issued.

### Syntax

```
Action: PJSIPShowAors
```

##### Arguments

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
