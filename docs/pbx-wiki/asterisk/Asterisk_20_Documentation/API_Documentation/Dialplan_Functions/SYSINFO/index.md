---
title: SYSINFO() - [func_sysinfo]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/SYSINFO/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SYSINFO() - [func\_sysinfo]

### Synopsis

Returns system information specified by parameter.

### Since

1.6.0

### Description

Returns information from a given parameter.

### Syntax

```
SYSINFO(parameter)
```

##### Arguments

- `parameter`

  - `loadavg` - System load average from past minute.
  - `numcalls` - Number of active calls currently in progress.
  - `uptime` - System uptime in hours.

    Note

    This parameter is dependant upon operating system.
  - `totalram` - Total usable main memory size in KiB.

    Note

    This parameter is dependant upon operating system.
  - `freeram` - Available memory size in KiB.

    Note

    This parameter is dependant upon operating system.
  - `bufferram` - Memory used by buffers in KiB.

    Note

    This parameter is dependant upon operating system.
  - `totalswap` - Total swap space still available in KiB.

    Note

    This parameter is dependant upon operating system.
  - `freeswap` - Free swap space still available in KiB.

    Note

    This parameter is dependant upon operating system.
  - `numprocs` - Number of current processes.

    Note

    This parameter is dependant upon operating system.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
