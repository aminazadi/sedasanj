---
title: VoiceMailPlayMsg()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/VoiceMailPlayMsg/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# VoiceMailPlayMsg()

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
