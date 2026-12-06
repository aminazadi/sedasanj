---
title: BlindTransfer()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/BlindTransfer/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# BlindTransfer()

### Synopsis

Blind transfer channel(s) to the extension and context provided

### Since

13.28.0, 16.5.0

### Description

Redirect all channels currently bridged to the caller channel to the specified destination.

The result of the application will be reported in the **BLINDTRANSFERSTATUS** channel variable:

- `BLINDTRANSFERSTATUS`

  - `SUCCESS` - Transfer succeeded.
  - `FAILURE` - Transfer failed.
  - `INVALID` - Transfer invalid.
  - `NOTPERMITTED` - Transfer not permitted.

### Syntax

```
BlindTransfer(exten,[context])
```

##### Arguments

- `exten` - Specify extension.
- `context` - Optionally specify a context. By default, Asterisk will use the caller channel context.

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
