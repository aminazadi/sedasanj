---
title: QueueRemove¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/QueueRemove/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# QueueRemove

### Synopsis

Remove interface from queue.

### Since

1.0.0

### Description

### Syntax

```
Action: QueueRemove
ActionID: <value>
Queue: <value>
Interface: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Queue` - The name of the queue to take action on.
- `Interface` - The interface (tech/name) to remove from queue.

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
