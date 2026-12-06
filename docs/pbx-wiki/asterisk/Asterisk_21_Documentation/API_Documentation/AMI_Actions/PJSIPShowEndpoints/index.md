---
title: PJSIPShowEndpoints¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/AMI_Actions/PJSIPShowEndpoints/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIPShowEndpoints

### Synopsis

Lists PJSIP endpoints.

### Since

12.0.0

### Description

Provides a listing of all endpoints. For each endpoint an 'EndpointList' event is raised that contains relevant attributes and status information. Once all endpoints have been listed an 'EndpointListComplete' event is issued.

### Syntax

```
Action: PJSIPShowEndpoints
```

##### Arguments

### Generated Version

This documentation was generated from Asterisk branch 21 using version GIT
