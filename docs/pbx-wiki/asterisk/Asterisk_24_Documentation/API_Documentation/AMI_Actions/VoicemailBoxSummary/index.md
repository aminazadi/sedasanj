---
title: VoicemailBoxSummary - [app_voicemail_imap]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Actions/VoicemailBoxSummary/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# VoicemailBoxSummary - [app\_voicemail\_imap]

### Synopsis

Show the mailbox contents of given voicemail user.

### Since

20.5.0, 18.20.0

### Description

Retrieves the contents of the given voicemail user's mailbox.

### Syntax

```
Action: VoicemailBoxSummary
ActionID: <value>
Context: <value>
Mailbox: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Context` - The context you want to check.
- `Mailbox` - The mailbox you want to check.

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
