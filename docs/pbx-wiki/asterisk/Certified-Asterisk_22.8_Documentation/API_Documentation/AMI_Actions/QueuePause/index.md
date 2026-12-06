---
title: QueuePause¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/QueuePause/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# QueuePause

### Synopsis

Makes a queue member temporarily unavailable.

### Since

1.2.0

### Description

Pause or unpause a member in a queue.

### Syntax

```
Action: QueuePause
ActionID: <value>
Interface: <value>
Paused: <value>
[Queue: <value>]
[Reason: <value>]
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Interface` - The name of the interface (tech/name) to pause or unpause.
- `Paused` - Pause or unpause the interface. Set to 'true' to pause the member or 'false' to unpause.
- `Queue` - The name of the queue in which to pause or unpause this member. If not specified, the member will be paused or unpaused in all the queues it is a member of.
- `Reason` - Text description, returned in the event QueueMemberPause.

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
