---
title: SpeechActivateGrammar()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/SpeechActivateGrammar/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SpeechActivateGrammar()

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
