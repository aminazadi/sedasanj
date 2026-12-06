---
title: ResetCDR()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/ResetCDR/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ResetCDR()

### Synopsis

Resets the Call Data Record.

### Description

This application causes the Call Data Record to be reset. Depending on the flags passed in, this can have several effects. With no options, a reset does the following:

1. The 'start' time is set to the current time.
2. If the channel is answered, the 'answer' time is set to the current time.
3. All variables are wiped from the CDR. Note that this step can be prevented with the 'v' option.

On the other hand, if the 'e' option is specified, the effects of the NoCDR application will be lifted. CDRs will be re-enabled for this channel.

Note

The 'e' option is deprecated. Please use the CDR\_PROP function instead.

### Syntax

```
ResetCDR([options])
```

##### Arguments

- `options`

  - `v` - Save the CDR variables during the reset.
  - `e` - Enable the CDRs for this channel only (negate effects of NoCDR).

### See Also

- [Dialplan Applications ForkCDR](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/ForkCDR)
- [Dialplan Applications NoCDR](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/NoCDR)
- [Dialplan Functions CDR\_PROP](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/CDR_PROP)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
