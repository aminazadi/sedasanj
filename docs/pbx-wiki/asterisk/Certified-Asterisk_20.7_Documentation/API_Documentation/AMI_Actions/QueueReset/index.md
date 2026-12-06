---
title: QueueReset¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/QueueReset/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# QueueReset

### Synopsis

Reset queue statistics.

### Since

1.6.2.0

### Description

Reset the statistics for a queue.

### Syntax

```
Action: QueueReset
ActionID: <value>
Queue: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Queue` - The name of the queue on which to reset statistics.

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
