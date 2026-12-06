---
title: SPEECH RECOGNIZE¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AGI_Commands/speech_recognize/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SPEECH RECOGNIZE

### Synopsis

Recognizes speech.

### Since

1.6.0

### Description

Plays back given *prompt* while listening for speech and dtmf.

### Syntax

```
SPEECH RECOGNIZE PROMPT TIMEOUT OFFSET
```

##### Arguments

- `prompt`
- `timeout`
- `offset`

### See Also

- [AGI Commands speech\_create](/Asterisk_24_Documentation/API_Documentation/AGI_Commands/speech_create)
- [AGI Commands speech\_set](/Asterisk_24_Documentation/API_Documentation/AGI_Commands/speech_set)
- [AGI Commands speech\_destroy](/Asterisk_24_Documentation/API_Documentation/AGI_Commands/speech_destroy)
- [AGI Commands speech\_load\_grammar](/Asterisk_24_Documentation/API_Documentation/AGI_Commands/speech_load_grammar)
- [AGI Commands speech\_unload\_grammar](/Asterisk_24_Documentation/API_Documentation/AGI_Commands/speech_unload_grammar)
- [AGI Commands speech\_activate\_grammar](/Asterisk_24_Documentation/API_Documentation/AGI_Commands/speech_activate_grammar)
- [AGI Commands speech\_deactivate\_grammar](/Asterisk_24_Documentation/API_Documentation/AGI_Commands/speech_deactivate_grammar)
- [Dialplan Applications AGI](/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
