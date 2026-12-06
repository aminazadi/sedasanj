---
title: MailboxStatus¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/AMI_Actions/MailboxStatus/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MailboxStatus

### Synopsis

Check mailbox.

### Since

0.4.0

### Description

Checks a voicemail account for status.

Returns whether there are messages waiting.

Message: Mailbox Status.

Mailbox: *mailboxid*.

Waiting: '0' if messages waiting, '1' if no messages waiting.

### Syntax

```
Action: MailboxStatus
ActionID: <value>
Mailbox: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Mailbox` - Full mailbox ID *mailbox*@*vm-context*.

### See Also

- [AMI Actions MailboxCount](/Asterisk_21_Documentation/API_Documentation/AMI_Actions/MailboxCount)

### Generated Version

This documentation was generated from Asterisk branch 21 using version GIT
