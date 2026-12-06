---
title: OSPFinish()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/OSPFinish/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# OSPFinish()

### Synopsis

Report OSP entry.

### Description

Report call state.

Input variables:

- `OSPINHANDLE` - The inbound call OSP transaction handle.
- `OSPOUTHANDLE` - The outbound call OSP transaction handle.
- `OSPAUTHSTATUS` - The OSPAuth status.
- `OSPLOOKUPSTATUS` - The OSPLookup status.
- `OSPNEXTSTATUS` - The OSPNext status.
- `OSPINAUDIOQOS` - The inbound call leg audio QoS string.
- `OSPOUTAUDIOQOS` - The outbound call leg audio QoS string.  
   This application sets the following channel variable upon completion:
- `OSPFINISHSTATUS` - The status of the OSPFinish attempt as a text string, one of

  - `SUCCESS`
  - `FAILED`
  - `ERROR`

### Syntax

```
OSPFinish([cause,[options]])
```

##### Arguments

- `cause` - Hangup cause.
- `options` - Reserved.

### See Also

- [Dialplan Applications OSPAuth](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/OSPAuth)
- [Dialplan Applications OSPLookup](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/OSPLookup)
- [Dialplan Applications OSPNext](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/OSPNext)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
