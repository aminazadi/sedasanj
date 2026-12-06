---
title: MWIGet¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/MWIGet/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MWIGet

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
