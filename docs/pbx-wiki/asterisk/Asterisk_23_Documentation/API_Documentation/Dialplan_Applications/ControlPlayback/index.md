---
title: ControlPlayback() - [app_controlplayback]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/ControlPlayback/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ControlPlayback() - [app\_controlplayback]

### Synopsis

Play a file with fast forward and rewind.

### Since

1.0.0

### Description

This application will play back the given *filename*.

It sets the following channel variables upon completion:

- `CPLAYBACKSTATUS` - Contains the status of the attempt as a text string

  - `SUCCESS`
  - `USERSTOPPED`
  - `REMOTESTOPPED`
  - `ERROR`
- `CPLAYBACKOFFSET` - Contains the offset in ms into the file where playback was at when it stopped. '-1' is end of file.
- `CPLAYBACKSTOPKEY` - If the playback is stopped by the user this variable contains the key that was pressed.

### Syntax

```
ControlPlayback(filename,[skipms,[ff,[rew,[stop,[pause,[restart,[options]]]]]]])
```

##### Arguments

- `filename`
- `skipms` - This is number of milliseconds to skip when rewinding or fast-forwarding.
- `ff` - Fast-forward when this DTMF digit is received. (defaults to '#')
- `rew` - Rewind when this DTMF digit is received. (defaults to '\*')
- `stop` - Stop playback when this DTMF digit is received.
- `pause` - Pause playback when this DTMF digit is received.
- `restart` - Restart playback when this DTMF digit is received.
- `options`

  - `o(time)`

    - `time` **required** - Start at *time* ms from the beginning of the file.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
