---
title: PJSIPShowResourceLists¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/PJSIPShowResourceLists/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIPShowResourceLists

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
