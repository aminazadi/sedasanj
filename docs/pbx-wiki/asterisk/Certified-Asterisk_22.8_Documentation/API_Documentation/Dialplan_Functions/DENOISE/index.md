---
title: DENOISE()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/DENOISE/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DENOISE()

### Synopsis

Apply noise reduction to audio on a channel.

### Since

1.6.1.0

### Description

The DENOISE function will apply noise reduction to audio on the channel that it is executed on. It is very useful for noisy analog lines, especially when adjusting gains or using AGC. Use 'rx' for audio received from the channel and 'tx' to apply the filter to the audio being sent to the channel.

Example: Apply noise reduction

```
exten => 1,1,Set(DENOISE(rx)=on)
exten => 1,2,Set(DENOISE(tx)=off)
```

### Syntax

```
DENOISE(channeldirection)
```

##### Arguments

- `channeldirection` - This can be either 'rx' or 'tx' the values that can be set to this are either 'on' and 'off'

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
