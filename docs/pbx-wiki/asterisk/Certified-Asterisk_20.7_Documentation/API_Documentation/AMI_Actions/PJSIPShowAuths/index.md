---
title: PJSIPShowAuths¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/PJSIPShowAuths/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIPShowAuths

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
