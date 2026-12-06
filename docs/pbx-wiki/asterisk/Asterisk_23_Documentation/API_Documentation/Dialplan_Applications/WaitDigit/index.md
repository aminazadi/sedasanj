---
title: WaitDigit() - [builtin]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/WaitDigit/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# WaitDigit() - [builtin]

### Synopsis

Waits for a digit to be entered.

### Since

15.0.0

### Description

This application waits for the user to press one of the accepted *digits* for a specified number of *seconds*.

- `WAITDIGITSTATUS` - This is the final status of the command

  - `ERROR` - Parameters are invalid.
  - `DTMF` - An accepted digit was received.
  - `TIMEOUT` - The timeout passed before any acceptable digits were received.
  - `CANCEL` - The channel has hungup or was redirected.
- `WAITDIGITRESULT` - The digit that was received, only set if **WAITDIGITSTATUS** is 'DTMF'.

### Syntax

```
WaitDigit([seconds,[digits]])
```

##### Arguments

- `seconds` - Can be passed with fractions of a second. For example, '1.5' will ask the application to wait for 1.5 seconds.
- `digits` - Digits to accept, all others are ignored.

### See Also

- [Dialplan Applications Wait](/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/Wait)
- [Dialplan Applications WaitExten](/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/WaitExten)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
