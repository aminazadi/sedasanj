---
title: DEVICE_STATE()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/DEVICE_STATE/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DEVICE\_STATE()

### Synopsis

Get or Set a device state.

### Since

1.6.0

### Description

The DEVICE\_STATE function can be used to retrieve the device state from any device state provider. For example:

NoOp(SIP/mypeer has state ${DEVICE\_STATE(SIP/mypeer)})

NoOp(Conference number 1234 has state ${DEVICE\_STATE(MeetMe:1234)})

The DEVICE\_STATE function can also be used to set custom device state from the dialplan. The 'Custom:' prefix must be used. For example:

Set(DEVICE\_STATE(Custom:lamp1)=BUSY)

Set(DEVICE\_STATE(Custom:lamp2)=NOT\_INUSE)

You can subscribe to the status of a custom device state using a hint in the dialplan:

exten => 1234,hint,Custom:lamp1

The possible values for both uses of this function are:

UNKNOWN | NOT\_INUSE | INUSE | BUSY | INVALID | UNAVAILABLE | RINGING | RINGINUSE | ONHOLD

### Syntax

```
DEVICE_STATE(device)
```

##### Arguments

- `device`

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
