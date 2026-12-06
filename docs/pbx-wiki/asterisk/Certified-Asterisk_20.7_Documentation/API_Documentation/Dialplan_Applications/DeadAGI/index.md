---
title: DeadAGI()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/DeadAGI/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DeadAGI()

### Synopsis

Executes AGI on a hungup channel.

### Description

Warning

This application is deprecated and may be removed in a future version of Asterisk. Use the replacement application 'AGI' instead of 'DeadAGI'.

Execute AGI on a 'dead' or hungup channel. See the documentation for the 'AGI' dialplan application for more information on invoking AGI on a channel.

This application sets the following channel variable upon completion:

- `AGISTATUS` - The status of the attempt to the run the AGI script text string, one of:

  - `SUCCESS`
  - `FAILURE`
  - `NOTFOUND`
  - `HANGUP`

### Syntax

```
DeadAGI(command,arg1,[arg2[,...]])
```

##### Arguments

- `command` - How AGI should be invoked on the channel.
- `args` - Arguments to pass to the AGI script or server.

  - `arg1` **required**
  - `arg2[,arg2...]`

### See Also

- [Dialplan Applications AGI](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/AGI)
- [Dialplan Applications EAGI](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/EAGI)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
