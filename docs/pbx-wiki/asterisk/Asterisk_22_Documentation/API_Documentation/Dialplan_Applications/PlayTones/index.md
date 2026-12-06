---
title: PlayTones() - [app_playtones]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/PlayTones/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PlayTones() - [app\_playtones]

### Synopsis

Play a tone list.

### Since

1.6.1.0

### Description

Plays a tone list. Execution will continue with the next step in the dialplan immediately while the tones continue to play.

See the sample *indications.conf* for a description of the specification of a tonelist.

### Syntax

```
PlayTones(arg)
```

##### Arguments

- `arg` - Arg is either the tone name defined in the *indications.conf* configuration file, or a directly specified list of frequencies and durations.

### See Also

- [Dialplan Applications StopPlayTones](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/StopPlayTones)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
