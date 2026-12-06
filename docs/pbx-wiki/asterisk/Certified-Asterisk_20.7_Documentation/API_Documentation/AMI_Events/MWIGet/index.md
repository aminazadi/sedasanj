---
title: MWIGet¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Events/MWIGet/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MWIGet

### Synopsis

Raised in response to a MWIGet command.

### Syntax

```
Event: MWIGet
[ActionID: <value>]
Mailbox: <value>
OldMessages: <value>
NewMessages: <value>
```

##### Arguments

- `ActionID`
- `Mailbox` - Specific mailbox ID.
- `OldMessages` - The number of old messages in the mailbox.
- `NewMessages` - The number of new messages in the mailbox.

### Class

REPORTING

### See Also

- [AMI Actions MWIGet](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/MWIGet)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
