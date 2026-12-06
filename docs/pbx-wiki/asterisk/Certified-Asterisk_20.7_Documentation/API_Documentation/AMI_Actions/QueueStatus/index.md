---
title: QueueStatus¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/QueueStatus/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# QueueStatus

### Synopsis

Show queue status.

### Since

0.5.0

### Description

Check the status of one or more queues.

### Syntax

```
Action: QueueStatus
ActionID: <value>
Queue: <value>
Member: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Queue` - Limit the response to the status of the specified queue.
- `Member` - Limit the response to the status of the specified member.

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
