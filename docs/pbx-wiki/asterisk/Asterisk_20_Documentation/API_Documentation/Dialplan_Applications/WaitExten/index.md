---
title: WaitExten() - [builtin]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/WaitExten/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# WaitExten() - [builtin]

### Synopsis

Waits for an extension to be entered.

### Since

13.8.0

### Description

This application waits for the user to enter a new extension for a specified number of *seconds*.

Warning

Use of the application 'WaitExten' within a macro will not function as expected. Please use the 'Read' application in order to read DTMF from a channel currently executing a macro.

### Syntax

```
WaitExten([seconds,[options]])
```

##### Arguments

- `seconds` - Can be passed with fractions of a second. For example, '1.5' will ask the application to wait for 1.5 seconds.
- `options`

  - `m(x)` - Provide music on hold to the caller while waiting for an extension.

    - `x` - Specify the class for music on hold. *CHANNEL(musicclass) will be used instead if set*
  - `d(x)` - Play indications tone on channel while waiting for digits.

    - `x` - Specify the indications tone to play. Default is 'dial' tone.

### See Also

- [Dialplan Applications BackGround](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/BackGround)
- [Dialplan Functions TIMEOUT](/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/TIMEOUT)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
