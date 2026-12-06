---
title: SKINNYdevices - [chan_skinny]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/SKINNYdevices/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# SKINNYdevices - [chan\_skinny]

### Synopsis

List SKINNY devices (text format).

### Since

1.6.2.0

### Description

Lists Skinny devices in text format with details on current status. Devicelist will follow as separate events, followed by a final event called DevicelistComplete.

### Syntax

```
Action: SKINNYdevices
ActionID: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
