---
title: VoicemailMove - [app_voicemail_imap]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AMI_Actions/VoicemailMove/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# VoicemailMove - [app\_voicemail\_imap]

### Synopsis

Move Voicemail between mailbox folders of given user.

### Since

20.5.0, 18.20.0

### Description

Move a given Voicemail between Folders within a user's Mailbox.

### Syntax

```
Action: VoicemailMove
ActionID: <value>
Context: <value>
Mailbox: <value>
Folder: <value>
ID: <value>
ToFolder: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Context` - The context of the Voicemail you want to move.
- `Mailbox` - The mailbox of the Voicemail you want to move.
- `Folder` - The Folder containing the Voicemail you want to move.
- `ID` - The ID of the Voicemail you want to move.
- `ToFolder` - The Folder you want to move the Voicemail to.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
