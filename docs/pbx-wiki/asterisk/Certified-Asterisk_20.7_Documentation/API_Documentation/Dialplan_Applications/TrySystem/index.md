---
title: TrySystem()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/TrySystem/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# TrySystem()

### Synopsis

Try executing a system command.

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
