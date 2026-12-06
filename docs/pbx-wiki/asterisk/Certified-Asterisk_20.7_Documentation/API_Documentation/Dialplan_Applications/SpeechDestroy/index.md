---
title: SpeechDestroy()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/SpeechDestroy/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SpeechDestroy()

### Synopsis

End speech recognition.

### Description

This destroys the information used by all the other speech recognition applications. If you call this application but end up wanting to recognize more speech, you must call SpeechCreate() again before calling any other application.

Hangs up the channel on failure. If this is not desired, use TryExec.

### Syntax

```
SpeechDestroy()
```

##### Arguments

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
