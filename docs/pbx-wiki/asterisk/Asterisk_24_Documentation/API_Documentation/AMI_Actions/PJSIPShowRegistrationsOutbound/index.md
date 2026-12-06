---
title: PJSIPShowRegistrationsOutbound - [res_pjsip_outbound_registration]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Actions/PJSIPShowRegistrationsOutbound/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIPShowRegistrationsOutbound - [res\_pjsip\_outbound\_registration]

### Synopsis

Lists PJSIP outbound registrations.

### Since

12.0.0

### Description

In response 'OutboundRegistrationDetail' events showing configuration and status information are raised for each outbound registration object. 'AuthDetail' events are raised for each associated auth object as well. Once all events are completed an 'OutboundRegistrationDetailComplete' is issued.

### Syntax

```
Action: PJSIPShowRegistrationsOutbound
```

##### Arguments

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
