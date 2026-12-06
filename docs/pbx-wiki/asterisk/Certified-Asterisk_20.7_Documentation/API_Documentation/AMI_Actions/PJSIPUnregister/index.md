---
title: PJSIPUnregister¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/PJSIPUnregister/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIPUnregister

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
