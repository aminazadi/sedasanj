---
title: QueueChangePriorityCaller¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/QueueChangePriorityCaller/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# QueueChangePriorityCaller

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
