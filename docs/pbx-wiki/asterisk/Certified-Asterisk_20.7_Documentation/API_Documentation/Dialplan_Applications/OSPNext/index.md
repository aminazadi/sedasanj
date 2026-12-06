---
title: OSPNext()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/OSPNext/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# OSPNext()

### Synopsis

Lookup next destination by OSP.

### Description

Looks up the next destination via OSP.

Input variables:

- `OSPINHANDLE` - The inbound call OSP transaction handle.
- `OSPOUTHANDLE` - The outbound call OSP transaction handle.
- `OSPINTIMELIMIT` - The inbound call duration limit in seconds.
- `OSPOUTCALLIDTYPES` - The outbound Call-ID types.
- `OSPDESTREMAILS` - The number of remained destinations.  
   Output variables:
- `OSPOUTTECH` - The outbound channel technology.
- `OSPDESTINATION` - The destination IP address.
- `OSPOUTCALLING` - The outbound calling number.
- `OSPOUTCALLED` - The outbound called number.
- `OSPOUTNETWORKID` - The outbound destination network ID.
- `OSPOUTNPRN` - The outbound routing number.
- `OSPOUTNPCIC` - The outbound carrier identification code.
- `OSPOUTNPDI` - The outbound number portability database dip indicator.
- `OSPOUTSPID` - The outbound service provider identity.
- `OSPOUTOCN` - The outbound operator company number.
- `OSPOUTSPN` - The outbound service provider name.
- `OSPOUTALTSPN` - The outbound alternate service provider name.
- `OSPOUTMCC` - The outbound mobile country code.
- `OSPOUTMNC` - The outbound mobile network code.
- `OSPOUTTOKEN` - The outbound OSP token.
- `OSPDESTREMAILS` - The number of remained destinations.
- `OSPOUTTIMELIMIT` - The outbound call duration limit in seconds.
- `OSPOUTCALLID` - The outbound Call-ID. Only for H.323.
- `OSPDIALSTR` - The outbound Dial command string.  
   This application sets the following channel variable upon completion:
- `OSPNEXTSTATUS` - The status of the OSPNext attempt as a text string, one of

  - `SUCCESS`
  - `FAILED`
  - `ERROR`

### Syntax

### See Also

- [Dialplan Applications OSPAuth](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/OSPAuth)
- [Dialplan Applications OSPLookup](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/OSPLookup)
- [Dialplan Applications OSPFinish](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/OSPFinish)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
