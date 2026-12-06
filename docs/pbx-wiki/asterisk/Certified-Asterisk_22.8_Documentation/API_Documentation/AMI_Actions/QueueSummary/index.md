---
title: QueueSummary¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/QueueSummary/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# QueueSummary

### Synopsis

Show queue summary.

### Since

1.6.0

### Description

Request the manager to send a QueueSummary event.

### Syntax

```
Action: QueueSummary
ActionID: <value>
Queue: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Queue` - Queue for which the summary is requested.

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
