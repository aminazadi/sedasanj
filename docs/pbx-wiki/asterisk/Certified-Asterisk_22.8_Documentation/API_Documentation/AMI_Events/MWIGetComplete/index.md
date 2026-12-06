---
title: MWIGetComplete¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/MWIGetComplete/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MWIGetComplete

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

- [AMI Actions MWIGet](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/MWIGet)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
