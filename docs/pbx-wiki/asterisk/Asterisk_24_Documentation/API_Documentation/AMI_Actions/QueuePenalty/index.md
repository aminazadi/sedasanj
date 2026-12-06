---
title: QueuePenalty - [app_queue]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Actions/QueuePenalty/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# QueuePenalty - [app\_queue]

### Synopsis

Set the penalty for a queue member.

### Since

1.6.0

### Description

Change the penalty of a queue member

### Syntax

```
Action: QueuePenalty
ActionID: <value>
Interface: <value>
Penalty: <value>
Queue: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Interface` - The interface (tech/name) of the member whose penalty to change.
- `Penalty` - The new penalty (number) for the member. Must be nonnegative.
- `Queue` - If specified, only set the penalty for the member of this queue. Otherwise, set the penalty for the member in all queues to which the member belongs.

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
