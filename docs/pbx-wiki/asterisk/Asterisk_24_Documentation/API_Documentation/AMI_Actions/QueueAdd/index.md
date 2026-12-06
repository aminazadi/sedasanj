---
title: QueueAdd - [app_queue]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Actions/QueueAdd/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# QueueAdd - [app\_queue]

### Synopsis

Add interface to queue.

### Since

1.0.0

### Description

### Syntax

```
Action: QueueAdd
ActionID: <value>
Queue: <value>
Interface: <value>
Penalty: <value>
Paused: <value>
[Reason: <value>]
MemberName: <value>
StateInterface: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Queue` - Queue's name.
- `Interface` - The name of the interface (tech/name) to add to the queue.
- `Penalty` - A penalty (number) to apply to this member. Asterisk will distribute calls to members with higher penalties only after attempting to distribute calls to those with lower penalty.
- `Paused` - To pause or not the member initially (true/false or 1/0).
- `Reason` - Text description why the member is paused.
- `MemberName` - Text alias for the interface.
- `StateInterface`

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
