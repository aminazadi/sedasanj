---
title: DAHDIScan() - [app_chanspy]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/DAHDIScan/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DAHDIScan() - [app\_chanspy]

### Synopsis

Scan DAHDI channels to monitor calls.

### Since

1.4.22

### Description

Allows a call center manager to monitor DAHDI channels in a convenient way. Use '#' to select the next channel and use '\*' to exit.

### Syntax

```
DAHDIScan([group])
```

##### Arguments

- `group` - Limit scanning to a channel *group* by setting this option.

### See Also

- [AMI Events ChanSpyStart](/Asterisk_22_Documentation/API_Documentation/AMI_Events/ChanSpyStart)
- [AMI Events ChanSpyStop](/Asterisk_22_Documentation/API_Documentation/AMI_Events/ChanSpyStop)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
