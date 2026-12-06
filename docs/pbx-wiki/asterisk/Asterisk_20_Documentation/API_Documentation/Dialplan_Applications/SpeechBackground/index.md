---
title: SpeechBackground() - [app_speech_utils]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/SpeechBackground/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SpeechBackground() - [app\_speech\_utils]

### Synopsis

Play a sound file and wait for speech to be recognized.

### Since

1.6.1.0

### Description

This application plays a sound file and waits for the person to speak. Once they start speaking playback of the file stops, and silence is heard. Once they stop talking the processing sound is played to indicate the speech recognition engine is working. Once results are available the application returns and results (score and text) are available using dialplan functions.

The first text and score are ${SPEECH\_TEXT(0)} AND ${SPEECH\_SCORE(0)} while the second are ${SPEECH\_TEXT(1)} and ${SPEECH\_SCORE(1)}.

The first argument is the sound file and the second is the timeout integer in seconds.

Hangs up the channel on failure. If this is not desired, use TryExec.

### Syntax

```
SpeechBackground(sound_file&[sound_file2[&...]],[timeout,[options]])
```

##### Arguments

- `sound_file` - Ampersand separated list of filenames. If the filename is a relative filename (it does not begin with a slash), it will be searched for in the Asterisk sounds directory. If the filename is able to be parsed as a URL, Asterisk will download the file and then begin playback on it. To include a literal '&' in the URL you can enclose the URL in single quotes.

  - `sound_file` **required**
  - `sound_file2[,sound_file2...]`
- `timeout` - Timeout integer in seconds. Note the timeout will only start once the sound file has stopped playing.
- `options`

  - `n` - Don't answer the channel if it has not already been answered.
  - `p` - Return partial results when backend is terminated by timeout.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
