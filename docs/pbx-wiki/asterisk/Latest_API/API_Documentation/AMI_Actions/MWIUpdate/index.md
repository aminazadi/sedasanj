---
title: MWIUpdate - [res_mwi_external_ami]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/AMI_Actions/MWIUpdate/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MWIUpdate - [res\_mwi\_external\_ami]

### Synopsis

Update the mailbox message counts.

### Since

12.1.0

### Description

Update the mailbox message counts.

### Syntax

```
Action: MWIUpdate
ActionID: <value>
Mailbox: <value>
OldMessages: <value>
NewMessages: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Mailbox` - Specific mailbox ID.
- `OldMessages` - The number of old messages in the mailbox. Defaults to zero if missing.
- `NewMessages` - The number of new messages in the mailbox. Defaults to zero if missing.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
