---
title: PJSIPShowEndpoints - [res_pjsip]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Actions/PJSIPShowEndpoints/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIPShowEndpoints - [res\_pjsip]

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

This documentation was generated from Asterisk branch 24 using version GIT
