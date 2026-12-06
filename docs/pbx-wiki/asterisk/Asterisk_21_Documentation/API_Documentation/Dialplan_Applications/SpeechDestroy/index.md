---
title: SpeechDestroy()¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/SpeechDestroy/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SpeechDestroy()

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

This documentation was generated from Asterisk branch 21 using version GIT
