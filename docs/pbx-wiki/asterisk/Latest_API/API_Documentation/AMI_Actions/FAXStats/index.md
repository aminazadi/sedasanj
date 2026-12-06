---
title: FAXStats - [res_fax]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/AMI_Actions/FAXStats/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# FAXStats - [res\_fax]

### Synopsis

Responds with fax statistics

### Since

13.0.0

### Description

Provides FAX statistics including the number of active sessions, reserved sessions, completed sessions, failed sessions, and the number of receive/transmit attempts. This command provides all of the non-technology specific information provided by the CLI command 'fax show stats'

### Syntax

```
Action: FAXStats
ActionID: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
