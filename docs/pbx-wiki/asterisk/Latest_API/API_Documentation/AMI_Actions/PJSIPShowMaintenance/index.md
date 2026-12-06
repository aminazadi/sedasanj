---
title: PJSIPShowMaintenance - [res_pjsip_maintenance]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/AMI_Actions/PJSIPShowMaintenance/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIPShowMaintenance - [res\_pjsip\_maintenance]

### Synopsis

Show maintenance mode status for PJSIP endpoints.

### Since

20.20.0, 22.10.0, 23.4.0

### Description

Emits one 'PJSIPMaintenanceStatus' event per result, followed by a 'PJSIPMaintenanceStatusComplete' event.

### Syntax

```
Action: PJSIPShowMaintenance
ActionID: <value>
[Endpoint: <value>]
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Endpoint` - If specified, show the status for this endpoint only. If omitted, list all endpoints currently in maintenance mode.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
