---
title: PJSIPRegister - [res_pjsip_outbound_registration]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AMI_Actions/PJSIPRegister/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIPRegister - [res\_pjsip\_outbound\_registration]

### Synopsis

Register an outbound registration.

### Since

13.2.0

### Description

Unregisters the specified (or all) outbound registration(s) then starts registration and schedules re-registrations according to configuration.

### Syntax

```
Action: PJSIPRegister
ActionID: <value>
Registration: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Registration` - The outbound registration to register or '\*all' to register them all.

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
