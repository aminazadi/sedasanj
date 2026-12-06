---
title: VoicemailRemove - [app_voicemail_imap]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/VoicemailRemove/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# VoicemailRemove - [app\_voicemail\_imap]

### Synopsis

Remove Voicemail from mailbox folder.

### Since

20.5.0, 18.20.0

### Description

Remove a given Voicemail from a user's Mailbox Folder.

### Syntax

```
Action: VoicemailRemove
ActionID: <value>
Context: <value>
Mailbox: <value>
Folder: <value>
ID: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Context` - The context of the Voicemail you want to remove.
- `Mailbox` - The mailbox of the Voicemail you want to remove.
- `Folder` - The Folder containing the Voicemail you want to remove.
- `ID` - The ID of the Voicemail you want to remove.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
