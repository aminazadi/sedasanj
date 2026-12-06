---
title: PJSIPShowRegistrationInboundContactStatuses - [res_pjsip_registrar]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/AMI_Actions/PJSIPShowRegistrationInboundContactStatuses/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIPShowRegistrationInboundContactStatuses - [res\_pjsip\_registrar]

### Synopsis

Lists ContactStatuses for PJSIP inbound registrations.

### Since

14.3.0, 13.14.0

### Description

In response, 'ContactStatusDetail' events showing status information are raised for each inbound registration (dynamic contact) object. Once all events are completed a 'ContactStatusDetailComplete' event is issued.

### Syntax

```
Action: PJSIPShowRegistrationInboundContactStatuses
```

##### Arguments

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
