---
title: PJSIPShowSubscriptionsOutbound - [res_pjsip_pubsub]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Actions/PJSIPShowSubscriptionsOutbound/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIPShowSubscriptionsOutbound - [res\_pjsip\_pubsub]

### Synopsis

Lists outbound subscriptions.

### Since

12.0.0

### Description

Provides a listing of all outbound subscriptions. An event 'OutboundSubscriptionDetail' is issued for each subscription object. Once all detail events are completed an 'OutboundSubscriptionDetailComplete' event is issued.

### Syntax

```
Action: PJSIPShowSubscriptionsOutbound
```

##### Arguments

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
