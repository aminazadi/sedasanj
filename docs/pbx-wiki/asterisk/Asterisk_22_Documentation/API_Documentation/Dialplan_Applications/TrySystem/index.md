---
title: TrySystem() - [app_system]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/TrySystem/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# TrySystem() - [app\_system]

### Synopsis

Try executing a system command.

### Since

1.0.0

### Description

Executes a command by using system().

Result of execution is returned in the **SYSTEMSTATUS** channel variable:

- `SYSTEMSTATUS`

  - `FAILURE` - Could not execute the specified command.
  - `SUCCESS` - Specified command successfully executed.
  - `APPERROR` - Specified command successfully executed, but returned error code.

### Syntax

```
TrySystem(command)
```

##### Arguments

- `command` - Command to execute

  Warning

  Do not use untrusted strings such as **CALLERID(num)** or **CALLERID(name)** as part of the command parameters. You risk a command injection attack executing arbitrary commands if the untrusted strings aren't filtered to remove dangerous characters. See function **FILTER()**.

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
