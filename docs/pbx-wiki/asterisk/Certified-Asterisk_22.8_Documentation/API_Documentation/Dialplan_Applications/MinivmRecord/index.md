---
title: MinivmRecord()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/MinivmRecord/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MinivmRecord()

### Synopsis

Receive Mini-Voicemail and forward via e-mail.

### Since

1.6.1.0

### Description

This application is part of the Mini-Voicemail system, configured in *minivm.conf*

MiniVM records audio file in configured format and forwards message to e-mail and pager.

If there's no user account for that address, a temporary account will be used with default options.

The recorded file name and path will be stored in **MVM\_FILENAME** and the duration of the message will be stored in **MVM\_DURATION**

Note

If the caller hangs up after the recording, the only way to send the message and clean up is to execute in the 'h' extension. The application will exit if any of the following DTMF digits are received and the requested extension exist in the current context.

- `MVM_RECORD_STATUS` - This is the status of the record operation

  - `SUCCESS`
  - `USEREXIT`
  - `FAILED`

### Syntax

```
MinivmRecord(username@domain,[options])
```

##### Arguments

- `mailbox`

  - `username` **required** - Voicemail username
  - `domain` **required** - Voicemail domain
- `options`

  - `0` - Jump to the 'o' extension in the current dialplan context.
  - `*` - Jump to the 'a' extension in the current dialplan context.
  - `g(gain)` - Use the specified amount of gain when recording the voicemail message. The units are whole-number decibels (dB).

    - `gain` - Amount of gain to use

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
