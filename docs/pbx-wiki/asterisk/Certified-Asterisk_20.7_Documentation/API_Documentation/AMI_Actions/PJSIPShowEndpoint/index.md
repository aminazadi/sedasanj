---
title: PJSIPShowEndpoint¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/PJSIPShowEndpoint/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIPShowEndpoint

### Synopsis

Detail listing of an endpoint and its objects.

### Since

12.0.0

### Description

Provides a detailed listing of options for a given endpoint. Events are issued showing the configuration and status of the endpoint and associated objects. These events include 'EndpointDetail', 'AorDetail', 'AuthDetail', 'TransportDetail', and 'IdentifyDetail'. Some events may be listed multiple times if multiple objects are associated (for instance AoRs). Once all detail events have been raised a final 'EndpointDetailComplete' event is issued.

### Syntax

```
Action: PJSIPShowEndpoint
ActionID: <value>
Endpoint: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Endpoint` - The endpoint to list.

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
