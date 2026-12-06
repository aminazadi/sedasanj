---
title: VoicemailUserStatus - [app_voicemail_imap]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AMI_Actions/VoicemailUserStatus/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# VoicemailUserStatus - [app\_voicemail\_imap]

### Synopsis

Show the status of given voicemail user's info.

### Since

16.0.0

### Description

Retrieves the status of the given voicemail user.

### Syntax

```
Action: VoicemailUserStatus
ActionID: <value>
Context: <value>
Mailbox: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Context` - The context you want to check.
- `Mailbox` - The mailbox you want to check.

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
