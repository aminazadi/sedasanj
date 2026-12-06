---
title: PJSIPShowResourceLists - [res_pjsip_pubsub]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AMI_Actions/PJSIPShowResourceLists/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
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

This documentation was generated from Asterisk branch 22 using version GIT
