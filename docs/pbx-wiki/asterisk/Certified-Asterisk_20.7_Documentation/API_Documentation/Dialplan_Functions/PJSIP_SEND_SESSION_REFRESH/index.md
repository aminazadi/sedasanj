---
title: PJSIP_SEND_SESSION_REFRESH()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/PJSIP_SEND_SESSION_REFRESH/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIP\_SEND\_SESSION\_REFRESH()

### Synopsis

W/O: Initiate a session refresh via an UPDATE or re-INVITE on an established media session

### Since

13.12.0, 14.1.0, 15.0.0

### Description

This function will cause the PJSIP stack to immediately refresh the media session for the channel. This will be done using either a re-INVITE (default) or an UPDATE request.

This is most useful when combined with the *PJSIP\_MEDIA\_OFFER* dialplan function, as it allows the formats in use on a channel to be re-negotiated after call setup.

Warning

The formats the endpoint supports are *not* checked or enforced by this function. Using this function to offer formats not supported by the endpoint *may* result in a loss of media.

Example: Re-negotiate format to g722

```
; Within some existing extension on an answered channel
same => n,Set(PJSIP_MEDIA_OFFER(audio)=!all,g722)
same => n,Set(PJSIP_SEND_SESSION_REFRESH()=invite)
```

### Syntax

```
PJSIP_SEND_SESSION_REFRESH([update_type])
```

##### Arguments

- `update_type` - The type of update to send. Default is 'invite'.

  - `invite` - Send the session refresh as a re-INVITE.
  - `update` - Send the session refresh as an UPDATE.

### See Also

- [Dialplan Functions PJSIP\_MEDIA\_OFFER](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/PJSIP_MEDIA_OFFER)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
