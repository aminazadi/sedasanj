---
title: QueueReload - [app_queue]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AMI_Actions/QueueReload/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# QueueReload - [app\_queue]

### Synopsis

Reload a queue, queues, or any sub-section of a queue or queues.

### Since

1.6.2.0

### Description

### Syntax

```
Action: QueueReload
ActionID: <value>
Queue: <value>
Members: <value>
Rules: <value>
Parameters: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Queue` - The name of the queue to take action on. If no queue name is specified, then all queues are affected.
- `Members` - Whether to reload the queue's members.

  - `yes`
  - `no`
- `Rules` - Whether to reload queuerules.conf

  - `yes`
  - `no`
- `Parameters` - Whether to reload the other queue options.

  - `yes`
  - `no`

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
