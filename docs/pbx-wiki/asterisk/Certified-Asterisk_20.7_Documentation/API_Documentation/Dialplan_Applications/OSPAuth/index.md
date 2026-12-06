---
title: OSPAuth()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/OSPAuth/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# OSPAuth()

### Synopsis

OSP Authentication.

### Description

Authenticate a call by OSP.

Input variables:

- `OSPINPEERIP` - The last hop IP address.
- `OSPINTOKEN` - The inbound OSP token.  
   Output variables:
- `OSPINHANDLE` - The inbound call OSP transaction handle.
- `OSPINTIMELIMIT` - The inbound call duration limit in seconds.  
   This application sets the following channel variable upon completion:
- `OSPAUTHSTATUS` - The status of OSPAuth attempt as a text string, one of

  - `SUCCESS`
  - `FAILED`
  - `ERROR`

### Syntax

```
OSPAuth([provider,[options]])
```

##### Arguments

- `provider` - The name of the provider that authenticates the call.
- `options` - Reserverd.

### See Also

- [Dialplan Applications OSPLookup](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/OSPLookup)
- [Dialplan Applications OSPNext](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/OSPNext)
- [Dialplan Applications OSPFinish](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/OSPFinish)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
