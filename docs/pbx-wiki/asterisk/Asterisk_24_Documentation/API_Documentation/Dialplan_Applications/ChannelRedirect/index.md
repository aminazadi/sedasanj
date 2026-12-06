---
title: ChannelRedirect() - [app_channelredirect]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/ChannelRedirect/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ChannelRedirect() - [app\_channelredirect]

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

This documentation was generated from Asterisk branch 24 using version GIT
