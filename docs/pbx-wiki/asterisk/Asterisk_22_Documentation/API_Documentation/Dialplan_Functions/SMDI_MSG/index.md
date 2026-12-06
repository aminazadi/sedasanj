---
title: SMDI_MSG() - [res_smdi]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/SMDI_MSG/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SMDI\_MSG() - [res\_smdi]

### Synopsis

Retrieve details about an SMDI message.

### Since

1.4.19

### Description

This function is used to access details of an SMDI message that was pulled from the incoming SMDI message queue using the SMDI\_MSG\_RETRIEVE() function.

### Syntax

```
SMDI_MSG(message_id,component)
```

##### Arguments

- `message_id`
- `component` - Valid message components are:

  - `number` - The message desk number
  - `terminal` - The message desk terminal
  - `station` - The forwarding station
  - `callerid` - The callerID of the calling party that was forwarded
  - `type` - The call type. The value here is the exact character that came in on the SMDI link. Typically, example values are:  
     Options:

    - `D` - Direct Calls
    - `A` - Forward All Calls
    - `B` - Forward Busy Calls
    - `N` - Forward No Answer Calls

### See Also

- [Dialplan Functions SMDI\_MSG\_RETRIEVE](/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/SMDI_MSG_RETRIEVE)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
