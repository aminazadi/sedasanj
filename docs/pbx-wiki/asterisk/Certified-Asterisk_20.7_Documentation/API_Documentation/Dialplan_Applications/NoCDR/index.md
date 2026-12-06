---
title: NoCDR()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/NoCDR/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# NoCDR()

### Synopsis

Tell Asterisk to not maintain a CDR for this channel.

### Description

This application will tell Asterisk not to maintain a CDR for the current channel. This does *NOT* mean that information is not tracked; rather, if the channel is hung up no CDRs will be created for that channel.

If a subsequent call to ResetCDR occurs, all non-finalized CDRs created for the channel will be enabled.

Note

This application is deprecated. Please use the CDR\_PROP function to disable CDRs on a channel.

### Syntax

```
NoCDR()
```

##### Arguments

### See Also

- [Dialplan Applications ResetCDR](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/ResetCDR)
- [Dialplan Functions CDR\_PROP](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/CDR_PROP)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
