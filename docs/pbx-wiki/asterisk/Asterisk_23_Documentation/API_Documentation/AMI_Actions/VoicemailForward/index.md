---
title: VoicemailForward - [app_voicemail_imap]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AMI_Actions/VoicemailForward/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# VoicemailForward - [app\_voicemail\_imap]

### Synopsis

Forward Voicemail from one mailbox folder to another between given users.

### Since

20.5.0, 18.20.0

### Description

Forward a given Voicemail from a user's Mailbox Folder to another user's Mailbox Folder. Can be used to copy between Folders within a mailbox by specifying the to context and user as the same as the from.

### Syntax

```
Action: VoicemailForward
ActionID: <value>
Context: <value>
Mailbox: <value>
Folder: <value>
ID: <value>
ToContext: <value>
ToMailbox: <value>
ToFolder: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Context` - The context of the Voicemail you want to move.
- `Mailbox` - The mailbox of the Voicemail you want to move.
- `Folder` - The Folder containing the Voicemail you want to move.
- `ID` - The ID of the Voicemail you want to move.
- `ToContext` - The context you want to move the Voicemail to.
- `ToMailbox` - The mailbox you want to move the Voicemail to.
- `ToFolder` - The Folder you want to move the Voicemail to.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
