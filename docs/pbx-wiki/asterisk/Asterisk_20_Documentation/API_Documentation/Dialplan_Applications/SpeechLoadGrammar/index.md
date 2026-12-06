---
title: SpeechLoadGrammar() - [app_speech_utils]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/SpeechLoadGrammar/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SpeechLoadGrammar() - [app\_speech\_utils]

### Synopsis

Load a grammar.

### Since

1.6.1.0

### Description

Load a grammar only on the channel, not globally.

Hangs up the channel on failure. If this is not desired, use TryExec.

### Syntax

```
SpeechLoadGrammar(grammar_name,path)
```

##### Arguments

- `grammar_name`
- `path`

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
