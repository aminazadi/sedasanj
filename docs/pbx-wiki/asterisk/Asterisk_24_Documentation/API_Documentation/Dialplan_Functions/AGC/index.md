---
title: AGC() - [func_speex]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/AGC/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AGC() - [func\_speex]

### Synopsis

Apply automatic gain control to audio on a channel.

### Since

1.6.1.0

### Description

The AGC function will apply automatic gain control to the audio on the channel that it is executed on. Using 'rx' for audio received and 'tx' for audio transmitted to the channel. When using this function you set a target audio level. It is primarily intended for use with analog lines, but could be useful for other channels as well. The target volume is set with a number between '1-32768'. The larger the number the louder (more gain) the channel will receive.

Example: Apply automatic gain control

```
exten => 1,1,Set(AGC(rx)=8000)
exten => 1,2,Set(AGC(tx)=off)
```

### Syntax

```
AGC(channeldirection)
```

##### Arguments

- `channeldirection` - This can be either 'rx' or 'tx'

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
