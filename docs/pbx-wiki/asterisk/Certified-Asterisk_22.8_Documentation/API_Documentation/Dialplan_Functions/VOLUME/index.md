---
title: VOLUME()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/VOLUME/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# VOLUME()

### Synopsis

Set or get the TX or RX volume of a channel.

### Since

1.6.0

### Description

The VOLUME function can be used to increase or decrease the 'tx' or 'rx' gain of any channel.

Example: Increase volume

```
same => n,Set(VOLUME(TX)=3)
```

Example: Increase volume

```
same => n,Set(VOLUME(RX)=2)
```

Example: Increase volume with DTMF control

```
same => n,Set(VOLUME(TX,p)=3)
```

Example: Increase RX volume with DTMF control

```
same => n,Set(VOLUME(RX,p)=3)
```

Example: Decrease RX volume

```
same => n,Set(VOLUME(RX)=-4)
```

Example: Reset to normal

```
same => n,Set(VOLUME(RX)=0)
```

### Syntax

```
VOLUME(direction,options)
```

##### Arguments

- `direction` - Must be 'TX' or 'RX'.
- `options`

  - `p` - Enable DTMF volume control

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
