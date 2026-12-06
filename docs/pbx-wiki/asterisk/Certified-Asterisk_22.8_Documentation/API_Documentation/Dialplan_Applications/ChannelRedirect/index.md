---
title: ChannelRedirect()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/ChannelRedirect/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ChannelRedirect()

### Synopsis

Redirects given channel to a dialplan target

### Since

1.4.0

### Description

Sends the specified channel to the specified extension priority

This application sets the following channel variables upon completion

- `CHANNELREDIRECT_STATUS` - Are set to the result of the redirection

  - `NOCHANNEL`
  - `SUCCESS`

### Syntax

```
ChannelRedirect(channel,[context,[extension,]]priority)
```

##### Arguments

- `channel`
- `context`
- `extension`
- `priority`

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
