---
title: SpeechProcessingSound() - [app_speech_utils]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/SpeechProcessingSound/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SpeechProcessingSound() - [app\_speech\_utils]

### Synopsis

Change background processing sound.

### Since

1.6.1.0

### Description

This changes the processing sound that SpeechBackground plays back when the speech recognition engine is processing and working to get results.

Hangs up the channel on failure. If this is not desired, use TryExec.

### Syntax

```
SpeechProcessingSound(sound_file)
```

##### Arguments

- `sound_file`

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
