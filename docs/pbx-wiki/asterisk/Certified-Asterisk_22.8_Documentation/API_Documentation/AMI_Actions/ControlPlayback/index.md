---
title: ControlPlayback¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/ControlPlayback/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ControlPlayback

### Synopsis

Control the playback of a file being played to a channel.

### Since

12.0.0

### Description

Control the operation of a media file being played back to a channel. Note that this AMI action does not initiate playback of media to channel, but rather controls the operation of a media operation that was already initiated on the channel.

Note

The 'pause' and 'restart' *Control* options will stop a playback operation if that operation was not initiated from the *ControlPlayback* application or the *control stream file* AGI command.

### Syntax

```
Action: ControlPlayback
ActionID: <value>
Channel: <value>
Control: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Channel` - The name of the channel that currently has a file being played back to it.
- `Control`

  - `stop` - Stop the playback operation.
  - `forward` - Move the current position in the media forward. The amount of time that the stream moves forward is determined by the *skipms* value passed to the application that initiated the playback.

    Note

    The default skipms value is '3000' ms.
  - `reverse` - Move the current position in the media backward. The amount of time that the stream moves backward is determined by the *skipms* value passed to the application that initiated the playback.

    Note

    The default skipms value is '3000' ms.
  - `pause` - Pause/unpause the playback operation, if supported. If not supported, stop the playback.
  - `restart` - Restart the playback operation, if supported. If not supported, stop the playback.

### See Also

- [Dialplan Applications Playback](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Playback)
- [Dialplan Applications ControlPlayback](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/ControlPlayback)
- [AGI Commands stream\_file](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/stream_file)
- [AGI Commands control\_stream\_file](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/control_stream_file)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
