---
title: SCRAMBLE() - [func_scramble]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/SCRAMBLE/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SCRAMBLE() - [func\_scramble]

### Synopsis

Scrambles audio on a channel.

### Since

16.21.0, 18.7.0

### Description

Scrambles audio on a channel using whole spectrum inversion. This is not intended to be used for securely scrambling audio. It merely renders obfuscates audio on a channel to render it unintelligible, as a privacy enhancement.

Example: Scramble speech in both directions

```
same => n,Set(SCRAMBLE()=both)
```

### Syntax

```
SCRAMBLE([direction])
```

##### Arguments

- `direction` - Must be 'TX' or 'RX' to limit to a specific direction, or 'both' for both directions. 'remove' will remove an existing scrambler.

### See Also

- [Dialplan Applications ChanSpy](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/ChanSpy)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
