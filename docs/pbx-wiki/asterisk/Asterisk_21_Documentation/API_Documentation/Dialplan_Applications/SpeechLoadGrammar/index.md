---
title: SpeechLoadGrammar()¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/SpeechLoadGrammar/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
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

This documentation was generated from Asterisk branch 21 using version GIT
