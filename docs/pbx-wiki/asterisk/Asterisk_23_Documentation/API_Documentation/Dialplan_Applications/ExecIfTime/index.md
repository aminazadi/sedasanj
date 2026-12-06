---
title: ExecIfTime() - [builtin]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/ExecIfTime/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ExecIfTime() - [builtin]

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

- [Dialplan Applications Exec](/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/Exec)
- [Dialplan Applications ExecIf](/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/ExecIf)
- [Dialplan Applications TryExec](/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/TryExec)
- [Dialplan Applications GotoIfTime](/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/GotoIfTime)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
