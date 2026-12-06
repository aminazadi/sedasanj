---
title: PJSIPUnregister - [res_pjsip_outbound_registration]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AMI_Actions/PJSIPUnregister/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIPUnregister - [res\_pjsip\_outbound\_registration]

### Synopsis

Unregister an outbound registration.

### Since

12.0.0

### Description

Unregisters the specified (or all) outbound registration(s) and stops future registration attempts. Call PJSIPRegister to start registration and schedule re-registrations according to configuration.

### Syntax

```
Action: PJSIPUnregister
ActionID: <value>
Registration: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Registration` - The outbound registration to unregister or '\*all' to unregister them all.

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
