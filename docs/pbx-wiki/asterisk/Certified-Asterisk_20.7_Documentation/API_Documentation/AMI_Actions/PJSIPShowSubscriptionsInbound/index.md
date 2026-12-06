---
title: PJSIPShowSubscriptionsInbound¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/PJSIPShowSubscriptionsInbound/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIPShowSubscriptionsInbound

### Synopsis

Lists subscriptions.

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
