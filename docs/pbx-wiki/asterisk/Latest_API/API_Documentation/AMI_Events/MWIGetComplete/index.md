---
title: MWIGetComplete - [res_mwi_external_ami]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/AMI_Events/MWIGetComplete/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MWIGetComplete - [res\_mwi\_external\_ami]

### Synopsis

Raised in response to a MWIGet command.

### Since

12.1.0

### Syntax

```
Event: MWIGetComplete
[ActionID: <value>]
EventList: <value>
ListItems: <value>
```

##### Arguments

- `ActionID`
- `EventList`
- `ListItems` - The number of mailboxes reported.

### Class

REPORTING

### See Also

- [AMI Actions MWIGet](/Asterisk_23_Documentation/API_Documentation/AMI_Actions/MWIGet)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
