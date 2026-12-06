---
title: SpeechDeactivateGrammar() - [app_speech_utils]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/SpeechDeactivateGrammar/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SpeechDeactivateGrammar() - [app\_speech\_utils]

### Synopsis

Deactivate a grammar.

### Since

1.6.1.0

### Description

This deactivates the specified grammar so that it is no longer recognized.

Hangs up the channel on failure. If this is not desired, use TryExec.

### Syntax

```
SpeechDeactivateGrammar(grammar_name)
```

##### Arguments

- `grammar_name` - The grammar name to deactivate

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
