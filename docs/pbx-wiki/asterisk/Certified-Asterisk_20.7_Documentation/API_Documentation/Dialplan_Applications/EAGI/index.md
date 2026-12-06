---
title: EAGI()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/EAGI/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# EAGI()

### Synopsis

Executes an EAGI compliant application.

### Description

Using 'EAGI' provides enhanced AGI, with incoming audio available out of band on file descriptor 3. In all other respects, it behaves in the same fashion as AGI. See the documentation for the 'AGI' dialplan application for more information on invoking AGI on a channel.

This application sets the following channel variable upon completion:

- `AGISTATUS` - The status of the attempt to the run the AGI script text string, one of:

  - `SUCCESS`
  - `FAILURE`
  - `NOTFOUND`
  - `HANGUP`

### Syntax

```
EAGI(command,arg1,[arg2[,...]])
```

##### Arguments

- `command` - How AGI should be invoked on the channel.
- `args` - Arguments to pass to the AGI script or server.

  - `arg1` **required**
  - `arg2[,arg2...]`

### See Also

- [Dialplan Applications AGI](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/AGI)
- [Dialplan Applications DeadAGI](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/DeadAGI)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
