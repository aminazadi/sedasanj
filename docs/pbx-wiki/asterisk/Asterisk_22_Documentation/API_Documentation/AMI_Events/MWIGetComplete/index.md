---
title: MWIGetComplete - [res_mwi_external_ami]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AMI_Events/MWIGetComplete/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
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

- [AMI Actions MWIGet](/Asterisk_22_Documentation/API_Documentation/AMI_Actions/MWIGet)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
