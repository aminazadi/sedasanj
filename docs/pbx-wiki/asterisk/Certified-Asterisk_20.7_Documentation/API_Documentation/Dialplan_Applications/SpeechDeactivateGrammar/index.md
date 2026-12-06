---
title: SpeechDeactivateGrammar()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/SpeechDeactivateGrammar/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SpeechDeactivateGrammar()

### Synopsis

Deactivate a grammar.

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
