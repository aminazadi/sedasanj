---
title: RECORDING_INFO() - [app_record]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/RECORDING_INFO/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# RECORDING\_INFO() - [app\_record]

### Synopsis

Retrieve information about a recording previously created using the Record application

### Description

Returns information about the previous recording created by 'Record'. This function cannot be used if no recordings have yet been completed.

### Syntax

```
RECORDING_INFO(property)
```

##### Arguments

- `property` - The property about the recording to retrieve.

  - `duration` - The duration, in milliseconds, of the recording.

### See Also

- [Dialplan Applications Record](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/Record)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
