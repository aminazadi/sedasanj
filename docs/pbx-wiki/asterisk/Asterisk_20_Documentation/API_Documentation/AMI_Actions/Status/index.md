---
title: Status - [builtin]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/Status/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Status - [builtin]

### Synopsis

List channel status.

### Since

0.2.0

### Description

Will return the status information of each channel along with the value for the specified channel variables.

### Syntax

```
Action: Status
ActionID: <value>
[Channel: <value>]
Variables: <value>
AllVariables: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Channel` - The name of the channel to query for status.
- `Variables` - Comma ',' separated list of variable to include.
- `AllVariables` - If set to "true", the Status event will include all channel variables for the requested channel(s).

  - `true`
  - `false`

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
