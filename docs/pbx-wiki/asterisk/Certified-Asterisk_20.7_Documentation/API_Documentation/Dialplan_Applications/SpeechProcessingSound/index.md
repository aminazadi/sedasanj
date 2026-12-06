---
title: SpeechProcessingSound()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/SpeechProcessingSound/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SpeechProcessingSound()

### Synopsis

Change background processing sound.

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
