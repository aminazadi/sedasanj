---
title: ConfbridgeStartRecord¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/ConfbridgeStartRecord/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ConfbridgeStartRecord

### Synopsis

Start recording a Confbridge conference.

### Since

10.0.0

### Description

Start recording a conference. If recording is already present an error will be returned. If RecordFile is not provided, the default record file specified in the conference's bridge profile will be used, if that is not present either a file will automatically be generated in the monitor directory.

### Syntax

```
Action: ConfbridgeStartRecord
ActionID: <value>
Conference: <value>
[RecordFile: <value>]
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Conference`
- `RecordFile`

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
