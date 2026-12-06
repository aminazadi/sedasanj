---
title: VMSayName() - [app_voicemail_imap]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/VMSayName/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# VMSayName() - [app\_voicemail\_imap]

### Synopsis

Play the name of a voicemail user

### Since

1.8.0

### Description

This application will say the recorded name of the voicemail user specified as the argument to this application. If no context is provided, 'default' is assumed.

Similar to the Background() application, playback of the recorded name can be interrupted by entering an extension, which will be searched for in the current context.

### Syntax

```
VMSayName([mailbox@[context]])
```

##### Arguments

- `mailbox`

  - `mailbox`
  - `context`

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
