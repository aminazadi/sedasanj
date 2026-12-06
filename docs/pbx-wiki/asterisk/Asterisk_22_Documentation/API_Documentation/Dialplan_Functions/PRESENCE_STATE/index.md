---
title: PRESENCE_STATE() - [func_presencestate]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/PRESENCE_STATE/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PRESENCE\_STATE() - [func\_presencestate]

### Synopsis

Get or Set a presence state.

### Since

11.0.0

### Description

The PRESENCE\_STATE function can be used to retrieve the presence from any presence provider. For example:

NoOp(SIP/mypeer has presence ${PRESENCE\_STATE(SIP/mypeer,value)})

NoOp(Conference number 1234 has presence message ${PRESENCE\_STATE(MeetMe:1234,message)})

The PRESENCE\_STATE function can also be used to set custom presence state from the dialplan. The 'CustomPresence:' prefix must be used. For example:

Set(PRESENCE\_STATE(CustomPresence:lamp1)=away,temporary,Out to lunch)

Set(PRESENCE\_STATE(CustomPresence:lamp2)=dnd,,Trying to get work done)

Set(PRESENCE\_STATE(CustomPresence:lamp3)=xa,T24gdmFjYXRpb24=,,e)

Set(BASE64\_LAMP3\_PRESENCE=${PRESENCE\_STATE(CustomPresence:lamp3,subtype,e)})

You can subscribe to the status of a custom presence state using a hint in the dialplan:

exten => 1234,hint,,CustomPresence:lamp1

The possible values for both uses of this function are:

not\_set | unavailable | available | away | xa | chat | dnd

### Syntax

```
PRESENCE_STATE(provider,field[,options])
```

##### Arguments

- `provider` - The provider of the presence, such as 'CustomPresence'
- `field` - Which field of the presence state information is wanted.

  - `value` - The current presence, such as 'away'
  - `subtype` - Further information about the current presence
  - `message` - A custom message that may indicate further details about the presence
- `options`

  - `e` - On Write - Use this option when the subtype and message provided are Base64 encoded. The values will be stored encoded within Asterisk, but all consumers of the presence state (e.g. the SIP presence event package) will receive decoded values.  
     On Read - Retrieves unencoded message/subtype in Base64 encoded form.

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
