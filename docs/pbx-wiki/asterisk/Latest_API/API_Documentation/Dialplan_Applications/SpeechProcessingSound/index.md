---
title: SpeechProcessingSound() - [app_speech_utils]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/Dialplan_Applications/SpeechProcessingSound/
system: asterisk
component: Latest_API
version: all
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

This documentation was generated from Asterisk branch 23 using version GIT
