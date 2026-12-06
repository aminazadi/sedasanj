---
title: MP3Player()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/MP3Player/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MP3Player()

### Synopsis

Play an MP3 file or M3U playlist file or stream.

### Since

0.1.0

### Description

Executes mpg123 to play the given location, which typically would be a mp3 filename or m3u playlist filename or a URL. Please read https://en.wikipedia.org/wiki/M3U to see what the M3U playlist file format is like.

Note that mpg123 does not support HTTPS, so use HTTP for web streams.

User can exit by pressing any key on the dialpad, or by hanging up.

Example: Play an MP3 playlist

```
exten => 1234,1,MP3Player(/var/lib/asterisk/playlist.m3u)
```

This application does not automatically answer and should be preceded by an application such as Answer() or Progress().  

### Syntax

```
MP3Player(Location)
```

##### Arguments

- `Location` - Location of the file to be played. (argument passed to mpg123)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
