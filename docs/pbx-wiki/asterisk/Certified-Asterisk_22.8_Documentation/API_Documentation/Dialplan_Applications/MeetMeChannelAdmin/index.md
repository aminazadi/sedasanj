---
title: MeetMeChannelAdmin()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/MeetMeChannelAdmin/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MeetMeChannelAdmin()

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
