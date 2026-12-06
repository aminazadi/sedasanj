---
title: SIPPEER()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/SIPPEER/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SIPPEER()

### Synopsis

Gets SIP peer information.

### Description

### Syntax

```
SIPPEER(peername,item)
```

##### Arguments

- `peername`
- `item`

  - `ip` - (default) The IP address.
  - `port` - The port number.
  - `mailbox` - The configured mailbox.
  - `context` - The configured context.
  - `expire` - The epoch time of the next expire.
  - `dynamic` - Is it dynamic? (yes/no).
  - `callerid_name` - The configured Caller ID name.
  - `callerid_num` - The configured Caller ID number.
  - `callgroup` - The configured Callgroup.
  - `pickupgroup` - The configured Pickupgroup.
  - `namedcallgroup` - The configured Named Callgroup.
  - `namedpickupgroup` - The configured Named Pickupgroup.
  - `codecs` - The configured codecs.
  - `status` - Status (if qualify=yes).
  - `regexten` - Extension activated at registration.
  - `limit` - Call limit (call-limit).
  - `busylevel` - Configured call level for signalling busy.
  - `curcalls` - Current amount of calls. Only available if call-limit is set.
  - `language` - Default language for peer.
  - `accountcode` - Account code for this peer.
  - `useragent` - Current user agent header used by peer.
  - `maxforwards` - The value used for SIP loop prevention in outbound requests
  - `chanvar[name]` - A channel variable configured with setvar for this peer.
  - `codec[x]` - Preferred codec index number *x* (beginning with zero).

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
