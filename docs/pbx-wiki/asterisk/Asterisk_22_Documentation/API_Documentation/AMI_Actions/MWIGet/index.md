---
title: MWIGet - [res_mwi_external_ami]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AMI_Actions/MWIGet/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MWIGet - [res\_mwi\_external\_ami]

### Synopsis

Get selected mailboxes with message counts.

### Since

12.1.0

### Description

Get a list of mailboxes with their message counts.

### Syntax

```
Action: MWIGet
ActionID: <value>
Mailbox: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Mailbox` - Mailbox ID in the form of / *regex*/ for all mailboxes matching the regular expression. Otherwise it is for a specific mailbox.

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
