---
title: PickupChan() - [app_directed_pickup]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/PickupChan/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PickupChan() - [app\_directed\_pickup]

### Synopsis

Pickup a ringing channel.

### Since

1.6.0

### Description

Pickup a specified *channel* if ringing.

### Syntax

```
PickupChan(channel&[channel2[&...]],[options])
```

##### Arguments

- `channel` -

  - `channel` **required**
  - `channel2[,channel2...]` List of channel names or channel uniqueids to pickup if ringing. For example, a channel name could be 'SIP/bob' or 'SIP/bob-00000000' to find 'SIP/bob-00000000'.
- `options`

  - `p` - Supplied channel names are prefixes. For example, 'SIP/bob' will match 'SIP/bob-00000000' and 'SIP/bobby-00000000'.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
