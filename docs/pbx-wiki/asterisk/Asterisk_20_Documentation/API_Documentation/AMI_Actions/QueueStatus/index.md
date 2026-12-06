---
title: QueueStatus - [app_queue]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/QueueStatus/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# QueueStatus - [app\_queue]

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

This documentation was generated from Asterisk branch 20 using version GIT
