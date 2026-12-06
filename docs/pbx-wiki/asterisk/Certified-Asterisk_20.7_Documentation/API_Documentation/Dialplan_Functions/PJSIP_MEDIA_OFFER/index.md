---
title: PJSIP_MEDIA_OFFER()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/PJSIP_MEDIA_OFFER/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIP\_MEDIA\_OFFER()

### Synopsis

Media and codec offerings to be set on an outbound SIP channel prior to dialing.

### Description

When read, returns the codecs offered based upon the media choice.

When written, sets the codecs to offer when an outbound dial attempt is made, or when a session refresh is sent using *PJSIP\_SEND\_SESSION\_REFRESH*.

### Syntax

```
PJSIP_MEDIA_OFFER(media)
```

##### Arguments

- `media` - types of media offered

### See Also

- [Dialplan Functions PJSIP\_SEND\_SESSION\_REFRESH](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/PJSIP_SEND_SESSION_REFRESH)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
