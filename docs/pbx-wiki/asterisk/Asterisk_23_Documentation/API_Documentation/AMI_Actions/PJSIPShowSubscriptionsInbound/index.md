---
title: PJSIPShowSubscriptionsInbound - [res_pjsip_pubsub]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AMI_Actions/PJSIPShowSubscriptionsInbound/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIPShowSubscriptionsInbound - [res\_pjsip\_pubsub]

### Synopsis

Lists inbound subscriptions.

### Since

12.0.0

### Description

Provides a listing of all inbound subscriptions. An event 'InboundSubscriptionDetail' is issued for each subscription object. Once all detail events are completed an 'InboundSubscriptionDetailComplete' event is issued.

### Syntax

```
Action: PJSIPShowSubscriptionsInbound
```

##### Arguments

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
