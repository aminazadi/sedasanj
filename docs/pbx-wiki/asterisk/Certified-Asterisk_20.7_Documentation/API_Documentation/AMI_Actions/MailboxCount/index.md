---
title: MailboxCount¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/MailboxCount/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MailboxCount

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

- [AMI Actions MailboxStatus](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/MailboxStatus)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
