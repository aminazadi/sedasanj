---
title: AttendedTransfer() - [app_attended_transfer]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/AttendedTransfer/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AttendedTransfer() - [app\_attended\_transfer]

### Synopsis

Attended transfer to the extension provided and TRANSFER\_CONTEXT

### Since

13.28.0, 16.5.0

### Description

Queue up attended transfer to the specified extension in the 'TRANSFER\_CONTEXT'.

Note that the attended transfer only work when two channels have answered and are bridged together.

Make sure to set Attended Transfer DTMF feature 'atxfer' and attended transfer is permitted.

The result of the application will be reported in the **ATTENDEDTRANSFERSTATUS** channel variable:

- `ATTENDEDTRANSFERSTATUS`

  - `SUCCESS` - Transfer successfully queued.
  - `FAILURE` - Transfer failed.
  - `NOTPERMITTED` - Transfer not permitted.

### Syntax

```
AttendedTransfer(exten)
```

##### Arguments

- `exten` - Specify extension.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
