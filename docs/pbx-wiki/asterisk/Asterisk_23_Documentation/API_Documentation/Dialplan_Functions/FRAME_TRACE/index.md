---
title: FRAME_TRACE() - [func_frame_trace]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/FRAME_TRACE/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# FRAME\_TRACE() - [func\_frame\_trace]

### Synopsis

View internal ast\_frames as they are read and written on a channel.

### Since

10.0.0

### Description

Examples:

Example: View only DTMF frames

```
exten => 1,1,Set(FRAME_TRACE(white)=DTMF_BEGIN,DTMF_END)
```

Example: View only DTMF frames

```
exten => 1,1,Set(FRAME_TRACE()=DTMF_BEGIN,DTMF_END)
```

Example: View everything except DTMF frames

```
exten => 1,1,Set(FRAME_TRACE(black)=DTMF_BEGIN,DTMF_END)
```

### Syntax

```
FRAME_TRACE(filter list type)
```

##### Arguments

- `filter list type` - A filter can be applied to the trace to limit what frames are viewed. This filter can either be a 'white' or 'black' list of frame types. When no filter type is present, 'white' is used. If no arguments are provided at all, all frames will be output.  
   Below are the different types of frames that can be filtered.

  - `DTMF_BEGIN`
  - `DTMF_END`
  - `VOICE`
  - `VIDEO`
  - `CONTROL`
  - `NULL`
  - `IAX`
  - `TEXT`
  - `TEXT_DATA`
  - `IMAGE`
  - `HTML`
  - `CNG`
  - `MODEM`

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
