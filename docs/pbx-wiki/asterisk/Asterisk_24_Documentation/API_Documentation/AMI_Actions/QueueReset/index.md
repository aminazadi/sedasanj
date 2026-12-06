---
title: QueueReset - [app_queue]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Actions/QueueReset/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# QueueReset - [app\_queue]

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

This documentation was generated from Asterisk branch 24 using version GIT
