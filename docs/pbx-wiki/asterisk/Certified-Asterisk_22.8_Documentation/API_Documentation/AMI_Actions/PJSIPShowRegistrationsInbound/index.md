---
title: PJSIPShowRegistrationsInbound¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/PJSIPShowRegistrationsInbound/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIPShowRegistrationsInbound

### Synopsis

Lists PJSIP inbound registrations.

### Since

12.0.0

### Description

In response, 'InboundRegistrationDetail' events showing configuration and status information are raised for all contacts, static or dynamic. Once all events are completed an 'InboundRegistrationDetailComplete' is issued.

Warning

This command just dumps all coonfigured AORs with contacts, even if the contact is a permanent one. To really get just inbound registrations, use 'PJSIPShowRegistrationInboundContactStatuses'.

### Syntax

```
Action: PJSIPShowRegistrationsInbound
```

##### Arguments

### See Also

- [AMI Actions PJSIPShowRegistrationInboundContactStatuses\_res\_pjsip\_registrar](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/PJSIPShowRegistrationInboundContactStatuses_res_pjsip_registrar)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
