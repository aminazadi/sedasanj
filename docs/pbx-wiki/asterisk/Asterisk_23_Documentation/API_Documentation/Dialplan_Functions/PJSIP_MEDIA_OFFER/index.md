---
title: PJSIP_MEDIA_OFFER() - [chan_pjsip]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/PJSIP_MEDIA_OFFER/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIP\_MEDIA\_OFFER() - [chan\_pjsip]

### Synopsis

Media and codec offerings to be set on an outbound SIP channel prior to dialing.

### Since

12.0.0

### Description

When read, returns the codecs offered based upon the media choice.

When written, sets the codecs to offer when an outbound dial attempt is made, or when a session refresh is sent using *PJSIP\_SEND\_SESSION\_REFRESH*.

### Syntax

```
PJSIP_MEDIA_OFFER(media)
```

##### Arguments

- `media` - The type of media offered

  - `audio` - Audio codecs to offer
  - `video` - Video codecs to offer

### See Also

- [Dialplan Functions PJSIP\_SEND\_SESSION\_REFRESH](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/PJSIP_SEND_SESSION_REFRESH)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
