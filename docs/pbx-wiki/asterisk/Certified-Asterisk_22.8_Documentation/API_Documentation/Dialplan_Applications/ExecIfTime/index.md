---
title: ExecIfTime()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/ExecIfTime/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ExecIfTime()

### Synopsis

Conditional application execution based on the current time.

### Since

13.8.0

### Description

This application will execute the specified dialplan application, with optional arguments, if the current time matches the given time specification.

### Syntax

```
ExecIfTime(times,weekdays,mdays,months,[timezone]?appname[(appargs]))
```

##### Arguments

- `day_condition`

  - `times` **required**
  - `weekdays` **required**
  - `mdays` **required**
  - `months` **required**
  - `timezone`
- `appname`

  - `appargs` **required**

### See Also

- [Dialplan Applications Exec](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Exec)
- [Dialplan Applications ExecIf](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/ExecIf)
- [Dialplan Applications TryExec](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/TryExec)
- [Dialplan Applications GotoIfTime](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/GotoIfTime)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
