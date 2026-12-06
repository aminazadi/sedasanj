---
title: PJSIPMaintenanceStatus - [res_pjsip_maintenance]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Events/PJSIPMaintenanceStatus/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIPMaintenanceStatus - [res\_pjsip\_maintenance]

### Synopsis

Reports the maintenance mode state of a PJSIP endpoint.

### Since

20.20.0, 22.10.0, 23.4.0

### Description

Emitted when an endpoint enters or leaves maintenance mode, and as a list entry in response to 'PJSIPShowMaintenance'.

### Syntax

```
Event: PJSIPMaintenanceStatus
Endpoint: <value>
Status: <value>
```

##### Arguments

- `Endpoint` - The PJSIP endpoint name.
- `Status` - Current maintenance state.

  - `enabled`
  - `disabled`

### Class

SYSTEM

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
