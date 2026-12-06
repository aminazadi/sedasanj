---
title: SET AUTOHANGUP¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AGI_Commands/set_autohangup/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SET AUTOHANGUP

### Synopsis

Autohangup channel in some time.

### Description

Cause the channel to automatically hangup at *time* seconds in the future. Of course it can be hungup before then as well. Setting to '0' will cause the autohangup feature to be disabled on this channel.

### Syntax

```
SET AUTOHANGUP TIME
```

##### Arguments

- `time`

### See Also

- [Dialplan Applications AGI](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
