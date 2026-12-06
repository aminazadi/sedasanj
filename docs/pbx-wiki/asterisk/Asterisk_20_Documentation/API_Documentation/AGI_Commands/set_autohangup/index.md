---
title: SET AUTOHANGUP¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AGI_Commands/set_autohangup/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# SET AUTOHANGUP

### Synopsis

Autohangup channel in some time.

### Since

0.4.0

### Description

Cause the channel to automatically hangup at *time* seconds in the future. Of course it can be hungup before then as well. Setting to '0' will cause the autohangup feature to be disabled on this channel.

### Syntax

```
SET AUTOHANGUP TIME
```

##### Arguments

- `time`

### See Also

- [Dialplan Applications AGI](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
