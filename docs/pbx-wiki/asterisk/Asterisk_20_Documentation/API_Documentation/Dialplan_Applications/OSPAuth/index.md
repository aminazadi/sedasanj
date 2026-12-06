---
title: OSPAuth() - [app_osplookup]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/OSPAuth/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# OSPAuth() - [app\_osplookup]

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

- [Dialplan Applications OSPLookup](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/OSPLookup)
- [Dialplan Applications OSPNext](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/OSPNext)
- [Dialplan Applications OSPFinish](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/OSPFinish)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
