---
title: SpeechDestroy() - [app_speech_utils]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/SpeechDestroy/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SpeechDestroy() - [app\_speech\_utils]

### Synopsis

End speech recognition.

### Since

1.6.1.0

### Description

This destroys the information used by all the other speech recognition applications. If you call this application but end up wanting to recognize more speech, you must call SpeechCreate() again before calling any other application.

Hangs up the channel on failure. If this is not desired, use TryExec.

### Syntax

```
SpeechDestroy()
```

##### Arguments

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
