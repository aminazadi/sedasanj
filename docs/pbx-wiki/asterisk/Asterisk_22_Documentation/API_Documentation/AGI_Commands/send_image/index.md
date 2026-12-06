---
title: SEND IMAGE¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AGI_Commands/send_image/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SEND IMAGE

### Synopsis

Sends images to channels supporting it.

### Since

0.4.0

### Description

Sends the given image on a channel. Most channels do not support the transmission of images. Returns '0' if image is sent, or if the channel does not support image transmission. Returns '-1' only on error/hangup. Image names should not include extensions.

### Syntax

```
SEND IMAGE IMAGE
```

##### Arguments

- `image`

### See Also

- [Dialplan Applications AGI](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
