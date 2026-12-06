---
title: MinivmGreet() - [app_minivm]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/MinivmGreet/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MinivmGreet() - [app\_minivm]

### Synopsis

Play Mini-Voicemail prompts.

### Since

1.6.1.0

### Description

This application is part of the Mini-Voicemail system, configured in minivm.conf.

MinivmGreet() plays default prompts or user specific prompts for an account.

Busy and unavailable messages can be chosen, but will be overridden if a temporary message exists for the account.

- `MVM_GREET_STATUS` - This is the status of the greeting playback.

  - `SUCCESS`
  - `USEREXIT`
  - `FAILED`

### Syntax

```
MinivmGreet(username@domain,[options])
```

##### Arguments

- `mailbox`

  - `username` **required** - Voicemail username
  - `domain` **required** - Voicemail domain
- `options`

  - `b` - Play the 'busy' greeting to the calling party.
  - `s` - Skip the playback of instructions for leaving a message to the calling party.
  - `u` - Play the 'unavailable' greeting.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
