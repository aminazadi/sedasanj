---
title: QueueChangePriorityCaller - [app_queue]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/QueueChangePriorityCaller/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# QueueChangePriorityCaller - [app\_queue]

### Synopsis

Change priority of a caller on queue.

### Since

15.0.0

### Description

### Syntax

```
Action: QueueChangePriorityCaller
ActionID: <value>
Queue: <value>
Caller: <value>
Priority: <value>
Immediate: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Queue` - The name of the queue to take action on.
- `Caller` - The caller (channel) to change priority on queue.
- `Priority` - Priority value for change for caller on queue.
- `Immediate` - When set to yes will cause the priority change to be reflected immediately, causing the channel to change position within the queue.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
