---
title: Playback()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Playback/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Playback()

### Synopsis

Play a file.

### Since

0.1.0

### Description

Plays back given filenames (do not put extension of wav/alaw etc). The Playback application answers the channel if no options are specified. If the file is non-existent it will fail.

This application sets the following channel variable upon completion:

- `PLAYBACKSTATUS` - The status of the playback attempt as a text string.

  - `SUCCESS`
  - `FAILED` See Also: Background (application) -- for playing sound files that are interruptible

WaitExten (application) -- wait for digits from caller, optionally play music on hold

### Syntax

```
Playback(filename&[filename2[&...]],[options])
```

##### Arguments

- `filenames` - Ampersand separated list of filenames. If the filename is a relative filename (it does not begin with a slash), it will be searched for in the Asterisk sounds directory. If the filename is able to be parsed as a URL, Asterisk will download the file and then begin playback on it. To include a literal '&' in the URL you can enclose the URL in single quotes.

  - `filename` **required**
  - `filename2[,filename2...]`
- `options` - Comma separated list of options

  - `skip` - Do not play if not answered
  - `noanswer` - Playback without answering, otherwise the channel will be answered before the sound is played.
  - `say` - Play using the say.conf file.
  - `mix` - Play using a mix of filename and the say.conf file.

### See Also

- [Dialplan Applications BackGround](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/BackGround)
- [Dialplan Applications WaitExten](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/WaitExten)
- [Dialplan Applications ControlPlayback](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/ControlPlayback)
- [AGI Commands stream\_file](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/stream_file)
- [AGI Commands control\_stream\_file](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/control_stream_file)
- [AMI Actions ControlPlayback](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/ControlPlayback)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
