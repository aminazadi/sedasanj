---
title: MWIDelete - [res_mwi_external_ami]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Actions/MWIDelete/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MWIDelete - [res\_mwi\_external\_ami]

### Synopsis

Delete selected mailboxes.

### Since

12.1.0

### Description

Delete the specified mailboxes.

### Syntax

```
Action: MWIDelete
ActionID: <value>
Mailbox: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Mailbox` - Mailbox ID in the form of / *regex*/ for all mailboxes matching the regular expression. Otherwise it is for a specific mailbox.

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
