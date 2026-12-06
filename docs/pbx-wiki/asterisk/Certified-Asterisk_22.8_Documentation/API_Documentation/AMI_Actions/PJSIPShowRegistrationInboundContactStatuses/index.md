---
title: PJSIPShowRegistrationInboundContactStatuses¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/PJSIPShowRegistrationInboundContactStatuses/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIPShowRegistrationInboundContactStatuses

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
