---
title: BackGround()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/BackGround/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# BackGround()

### Synopsis

Play an audio file while waiting for digits of an extension to go to.

### Since

13.8.0

### Description

This application will play the given list of files *(do not put extension)* while waiting for an extension to be dialed by the calling channel. To continue waiting for digits after this application has finished playing files, the 'WaitExten' application should be used.

If one of the requested sound files does not exist, call processing will be terminated.

This application sets the following channel variable upon completion:

- `BACKGROUNDSTATUS` - The status of the background attempt as a text string.

  - `SUCCESS`
  - `FAILED`

### Syntax

```
BackGround(filename1&[filename2[&...]],[options,[langoverride,[context]]])
```

##### Arguments

- `filenames` - Ampersand separated list of filenames. If the filename is a relative filename (it does not begin with a slash), it will be searched for in the Asterisk sounds directory. If the filename is able to be parsed as a URL, Asterisk will download the file and then begin playback on it. To include a literal '&' in the URL you can enclose the URL in single quotes.

  - `filename1` **required**
  - `filename2[,filename2...]`
- `options`

  - `s` - Causes the playback of the message to be skipped if the channel is not in the 'up' state (i.e. it hasn't been answered yet). If this happens, the application will return immediately.
  - `n` - Don't answer the channel before playing the files.
  - `m` - Only break if a digit hit matches a one digit extension in the destination context.
  - `p` - Do not allow playback to be interrupted with digits.
- `langoverride` - Explicitly specifies which language to attempt to use for the requested sound files.
- `context` - This is the dialplan context that this application will use when exiting to a dialed extension.

### See Also

- [Dialplan Applications ControlPlayback](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/ControlPlayback)
- [Dialplan Applications WaitExten](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/WaitExten)
- [Dialplan Applications BackgroundDetect](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/BackgroundDetect)
- [Dialplan Functions TIMEOUT](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/TIMEOUT)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
