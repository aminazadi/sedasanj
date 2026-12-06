---
title: Page()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Page/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Page()

### Synopsis

Page series of phones

### Since

1.2.0

### Description

Places outbound calls to the given *technology*/*resource* and dumps them into a conference bridge as muted participants. The original caller is dumped into the conference as a speaker and the room is destroyed when the original caller leaves.

### Syntax

```
Page(Technology/Resource&[Technology2/Resource2[&...]],[options,[timeout]]])
```

##### Arguments

- `Technology/Resource`

  - `Technology/Resource` **required** - Specification of the device(s) to dial. These must be in the format of 'Technology/Resource', where *Technology* represents a particular channel driver, and *Resource* represents a resource available to that particular channel driver.
  - `Technology2/Resource2[,Technology2/Resource2...]` - Optional extra devices to dial in parallel  
     If you need more than one, enter them as Technology2/Resource2& Technology3/Resource3&.....
- `options`

  - `b(context^exten^priority)` - Before initiating an outgoing call, Gosub to the specified location using the newly created channel. The Gosub will be executed for each destination channel.

    - `context`
    - `exten`
    - `priority (params )` **required**

      - `arg1[^arg1...]` **required**
      - `argN`
  - `B(context^exten^priority)` - Before initiating the outgoing call(s), Gosub to the specified location using the current channel.

    - `context`
    - `exten`
    - `priority (params )` **required**

      - `arg1[^arg1...]` **required**
      - `argN`
  - `d` - Full duplex audio
  - `i` - Ignore attempts to forward the call
  - `q` - Quiet, do not play beep to caller
  - `r` - Record the page into a file ( 'CONFBRIDGE(bridge,record\_conference)')
  - `s` - Only dial a channel if its device state says that it is 'NOT\_INUSE'
  - `A(x)` - Play an announcement to all paged participants

    - `x` **required** - The announcement to playback to all devices
  - `n` - Do not play announcement to caller (alters 'A(x)' behavior)
- `timeout` - Specify the length of time that the system will attempt to connect a call. After this duration, any page calls that have not been answered will be hung up by the system.

### See Also

- [Dialplan Applications ConfBridge](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/ConfBridge)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
