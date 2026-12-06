---
title: IAXPEER()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/IAXPEER/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# IAXPEER()

### Synopsis

Gets IAX peer information.

### Since

1.2.0

### Description

Gets information associated with the specified IAX2 peer.

### Syntax

```
IAXPEER(peername,item)
```

##### Arguments

- `peername`

  - `CURRENTCHANNEL` - If *peername* is specified to this value, return the IP address of the endpoint of the current channel
- `item` - If *peername* is specified, valid items are:

  - `ip` - (default) The IP address.
  - `status` - The peer's status (if 'qualify=yes')
  - `mailbox` - The configured mailbox.
  - `context` - The configured context.
  - `expire` - The epoch time of the next expire.
  - `dynamic` - Is it dynamic? (yes/no).
  - `callerid_name` - The configured Caller ID name.
  - `callerid_num` - The configured Caller ID number.
  - `codecs` - The configured codecs.
  - `codec[x]` - Preferred codec index number *x* (beginning with '0')

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
