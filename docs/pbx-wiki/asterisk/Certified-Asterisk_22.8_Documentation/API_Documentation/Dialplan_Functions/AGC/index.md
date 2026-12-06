---
title: AGC()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/AGC/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AGC()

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
