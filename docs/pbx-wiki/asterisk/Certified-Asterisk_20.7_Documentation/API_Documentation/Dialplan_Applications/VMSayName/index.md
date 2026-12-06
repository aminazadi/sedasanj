---
title: VMSayName()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/VMSayName/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# VMSayName()

### Synopsis

Play the name of a voicemail user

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
