---
title: Status¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/Status/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Status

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
