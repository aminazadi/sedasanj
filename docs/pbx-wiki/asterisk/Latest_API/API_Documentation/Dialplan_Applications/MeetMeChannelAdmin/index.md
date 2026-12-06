---
title: MeetMeChannelAdmin() - [app_meetme]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/Dialplan_Applications/MeetMeChannelAdmin/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MeetMeChannelAdmin() - [app\_meetme]

### Synopsis

MeetMe conference Administration (channel specific).

### Since

1.6.0

### Description

Run admin *command* for a specific *channel* in any conference.

### Syntax

```
MeetMeChannelAdmin(channel,command)
```

##### Arguments

- `channel`
- `command`

  - `k` - Kick the specified user out of the conference he is in.
  - `m` - Unmute the specified user.
  - `M` - Mute the specified user.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
