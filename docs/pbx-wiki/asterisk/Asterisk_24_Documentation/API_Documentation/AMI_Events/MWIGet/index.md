---
title: MWIGet - [res_mwi_external_ami]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Events/MWIGet/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MWIGet - [res\_mwi\_external\_ami]

### Synopsis

Raised in response to a MWIGet command.

### Since

12.1.0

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

- [AMI Actions MWIGet](/Asterisk_24_Documentation/API_Documentation/AMI_Actions/MWIGet)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
