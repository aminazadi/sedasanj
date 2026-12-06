---
title: SpeechStart()¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/SpeechStart/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SpeechStart()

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

This documentation was generated from Asterisk branch 21 using version GIT
