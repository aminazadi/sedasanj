---
title: SpeechStart() - [app_speech_utils]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/SpeechStart/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SpeechStart() - [app\_speech\_utils]

### Synopsis

Start recognizing voice in the audio stream.

### Since

1.6.1.0

### Description

Tell the speech recognition engine that it should start trying to get results from audio being fed to it.

Hangs up the channel on failure. If this is not desired, use TryExec.

### Syntax

```
SpeechStart()
```

##### Arguments

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
