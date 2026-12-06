---
title: MailboxCount - [builtin]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/MailboxCount/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# MailboxCount - [builtin]

### Synopsis

Check Mailbox Message Count.

### Since

0.5.0

### Description

Checks a voicemail account for new messages.

Returns number of urgent, new and old messages.

Message: Mailbox Message Count

Mailbox: *mailboxid*

UrgentMessages: *count*

NewMessages: *count*

OldMessages: *count*

### Syntax

```
Action: MailboxCount
ActionID: <value>
Mailbox: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Mailbox` - Full mailbox ID *mailbox*@*vm-context*.

### See Also

- [AMI Actions MailboxStatus](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/MailboxStatus)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
