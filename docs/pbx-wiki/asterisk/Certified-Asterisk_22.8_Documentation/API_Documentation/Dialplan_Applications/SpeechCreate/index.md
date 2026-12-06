---
title: SpeechCreate()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/SpeechCreate/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SpeechCreate()

### Synopsis

Create a Speech Structure.

### Since

1.6.1.0

### Description

This application creates information to be used by all the other applications. It must be called before doing any speech recognition activities such as activating a grammar. It takes the engine name to use as the argument, if not specified the default engine will be used.

Sets the ERROR channel variable to 1 if the engine cannot be used.

### Syntax

```
SpeechCreate(engine_name)
```

##### Arguments

- `engine_name`

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
