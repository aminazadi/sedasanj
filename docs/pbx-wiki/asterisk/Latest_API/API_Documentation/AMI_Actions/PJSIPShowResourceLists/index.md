---
title: PJSIPShowResourceLists - [res_pjsip_pubsub]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/AMI_Actions/PJSIPShowResourceLists/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIPShowResourceLists - [res\_pjsip\_pubsub]

### Synopsis

Displays settings for configured resource lists.

### Since

13.0.0

### Description

Provides a listing of all resource lists. An event 'ResourceListDetail' is issued for each resource list object. Once all detail events are completed a 'ResourceListDetailComplete' event is issued.

### Syntax

```
Action: PJSIPShowResourceLists
```

##### Arguments

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
