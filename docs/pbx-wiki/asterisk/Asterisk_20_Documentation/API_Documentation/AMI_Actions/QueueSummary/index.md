---
title: QueueSummary - [app_queue]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/QueueSummary/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# QueueSummary - [app\_queue]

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

This documentation was generated from Asterisk branch 20 using version GIT
