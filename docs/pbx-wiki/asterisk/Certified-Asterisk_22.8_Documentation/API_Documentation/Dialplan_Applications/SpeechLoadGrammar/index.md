---
title: SpeechLoadGrammar()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/SpeechLoadGrammar/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SpeechLoadGrammar()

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
