---
title: VoiceMail() - [app_voicemail_imap]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/VoiceMail/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# VoiceMail() - [app\_voicemail\_imap]

### Synopsis

Leave a Voicemail message.

### Since

0.1.0

### Description

This application allows the calling party to leave a message for the specified list of mailboxes. When multiple mailboxes are specified, the greeting will be taken from the first mailbox specified. Dialplan execution will stop if the specified mailbox does not exist.

The Voicemail application will exit if any of the following DTMF digits are received:

- `0` - Jump to the 'o' extension in the current dialplan context.
- `*` - Jump to the 'a' extension in the current dialplan context.  
   This application will set the following channel variable upon completion:
- `VMSTATUS` - This indicates the status of the execution of the VoiceMail application.

  - `SUCCESS`
  - `USEREXIT`
  - `FAILED`

### Syntax

```
VoiceMail(mailbox1&[mailbox2[&...]],[options])
```

##### Arguments

- `mailboxs`

  - `mailbox1` **required**

    - `mailbox` **required**
    - `context`
  - `mailbox2[,mailbox2...]`

    - `mailbox` **required**
    - `context`
- `options`

  - `b` - Play the 'busy' greeting to the calling party.
  - `d(c)` - Accept digits for a new extension in context *c*, if played during the greeting. Context defaults to the current context.

    - `c`
  - `e` - Play greetings as early media -- only answer the channel just before accepting the voice message.
  - `g(#)` - Use the specified amount of gain when recording the voicemail message. The units are whole-number decibels (dB). Only works on supported technologies, which is DAHDI only.

    - `#` **required**
  - `s` - Skip the playback of instructions for leaving a message to the calling party.
  - `S` - Skip the playback of instructions for leaving a message to the calling party, but only if a greeting has been recorded by the mailbox user.
  - `t(x)` - Play a custom beep tone to the caller instead of the default one. If this option is used but no file is specified, the beep is suppressed.

    - `x`
  - `u` - Play the 'unavailable' greeting.
  - `U` - Mark message as 'URGENT'.
  - `P` - Mark message as 'PRIORITY'.

### See Also

- [Dialplan Applications VoiceMailMain](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/VoiceMailMain)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
