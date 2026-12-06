---
title: ResetCDR()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/ResetCDR/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ResetCDR()

### Synopsis

Resets the Call Data Record.

### Since

12.0.0

### Description

This application causes the Call Data Record to be reset. Depending on the flags passed in, this can have several effects. With no options, a reset does the following:

1. The 'start' time is set to the current time.
2. If the channel is answered, the 'answer' time is set to the current time.
3. All variables are wiped from the CDR. Note that this step can be prevented with the 'v' option.

### Syntax

```
ResetCDR([options])
```

##### Arguments

- `options`

  - `v` - Save the CDR variables during the reset.

### See Also

- [Dialplan Applications ForkCDR](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/ForkCDR)
- [Dialplan Functions CDR\_PROP](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/CDR_PROP)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
