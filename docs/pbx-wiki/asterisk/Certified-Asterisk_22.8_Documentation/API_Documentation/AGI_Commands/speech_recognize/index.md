---
title: SPEECH RECOGNIZE¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/speech_recognize/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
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

- [AGI Commands speech\_create](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/speech_create)
- [AGI Commands speech\_set](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/speech_set)
- [AGI Commands speech\_destroy](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/speech_destroy)
- [AGI Commands speech\_load\_grammar](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/speech_load_grammar)
- [AGI Commands speech\_unload\_grammar](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/speech_unload_grammar)
- [AGI Commands speech\_activate\_grammar](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/speech_activate_grammar)
- [AGI Commands speech\_deactivate\_grammar](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/speech_deactivate_grammar)
- [Dialplan Applications AGI](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
