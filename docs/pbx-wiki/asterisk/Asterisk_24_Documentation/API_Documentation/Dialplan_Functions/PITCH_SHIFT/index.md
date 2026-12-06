---
title: PITCH_SHIFT() - [func_pitchshift]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/PITCH_SHIFT/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PITCH\_SHIFT() - [func\_pitchshift]

### Synopsis

Pitch shift both tx and rx audio streams on a channel.

### Since

1.8.0

### Description

Examples:

Example: Raises pitch an octave

```
exten => 1,1,Set(PITCH_SHIFT(tx)=highest)
```

Example: Raises pitch more

```
exten => 1,1,Set(PITCH_SHIFT(rx)=higher)
```

Example: Raises pitch

```
exten => 1,1,Set(PITCH_SHIFT(both)=high)
```

Example: Lowers pitch

```
exten => 1,1,Set(PITCH_SHIFT(rx)=low)
```

Example: Lowers pitch more

```
exten => 1,1,Set(PITCH_SHIFT(tx)=lower)
```

Example: Lowers pitch an octave

```
exten => 1,1,Set(PITCH_SHIFT(both)=lowest)
```

Example: Lowers pitch

```
exten => 1,1,Set(PITCH_SHIFT(rx)=0.8)
```

Example: Raises pitch

```
exten => 1,1,Set(PITCH_SHIFT(tx)=1.5)
```

### Syntax

```
PITCH_SHIFT(channel direction)
```

##### Arguments

- `channel direction` - Direction can be either 'rx', 'tx', or 'both'. The direction can either be set to a valid floating point number between 0.1 and 4.0 or one of the enum values listed below. A value of 1.0 has no effect. Greater than 1 raises the pitch. Lower than 1 lowers the pitch.  
   The pitch amount can also be set by the following values

  - `highest`
  - `higher`
  - `high`
  - `low`
  - `lower`
  - `lowest`

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
