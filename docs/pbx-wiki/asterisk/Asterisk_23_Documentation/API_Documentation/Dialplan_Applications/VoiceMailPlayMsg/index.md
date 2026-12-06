---
title: VoiceMailPlayMsg() - [app_voicemail_imap]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/VoiceMailPlayMsg/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# VoiceMailPlayMsg() - [app\_voicemail\_imap]

### Synopsis

Play a single voice mail msg from a mailbox by msg id.

### Since

11.0.0

### Description

This application sets the following channel variable upon completion:

- `VOICEMAIL_PLAYBACKSTATUS` - The status of the playback attempt as a text string.

  - `SUCCESS`
  - `FAILED`

### Syntax

```
VoiceMailPlayMsg([mailbox@[context]],msg_id)
```

##### Arguments

- `mailbox`

  - `mailbox`
  - `context`
- `msg_id` - The msg id of the msg to play back.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
