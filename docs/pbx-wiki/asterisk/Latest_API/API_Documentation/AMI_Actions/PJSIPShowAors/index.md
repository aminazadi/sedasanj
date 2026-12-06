---
title: PJSIPShowAors - [res_pjsip]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/AMI_Actions/PJSIPShowAors/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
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

This documentation was generated from Asterisk branch 23 using version GIT
