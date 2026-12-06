---
title: SpeechActivateGrammar() - [app_speech_utils]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/SpeechActivateGrammar/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SpeechActivateGrammar() - [app\_speech\_utils]

### Synopsis

Activate a grammar.

### Since

1.6.1.0

### Description

This activates the specified grammar to be recognized by the engine. A grammar tells the speech recognition engine what to recognize, and how to portray it back to you in the dialplan. The grammar name is the only argument to this application.

Hangs up the channel on failure. If this is not desired, use TryExec.

### Syntax

```
SpeechActivateGrammar(grammar_name)
```

##### Arguments

- `grammar_name`

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
