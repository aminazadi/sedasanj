---
title: QueueParams - [app_queue]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Events/QueueParams/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# QueueParams - [app\_queue]

### Synopsis

Raised in response to the QueueStatus action.

### Since

16.24.0, 18.10.0, 19.2.0

### Syntax

```
Event: QueueParams
Max: <value>
Strategy: <value>
Calls: <value>
Holdtime: <value>
TalkTime: <value>
Completed: <value>
Abandoned: <value>
ServiceLevelPerf: <value>
ServiceLevelPerf2: <value>
```

##### Arguments

- `Max` - The name of the queue.
- `Strategy` - The strategy of the queue.
- `Calls` - The queue member's channel technology or location.
- `Holdtime` - The queue's hold time.
- `TalkTime` - The queue's talk time.
- `Completed` - The queue's completion time.
- `Abandoned` - The queue's call abandonment metric.
- `ServiceLevelPerf` - Primary service level performance metric.
- `ServiceLevelPerf2` - Secondary service level performance metric.

### Class

AGENT

### See Also

- [AMI Events QueueMember](/Asterisk_24_Documentation/API_Documentation/AMI_Events/QueueMember)
- [AMI Events QueueEntry](/Asterisk_24_Documentation/API_Documentation/AMI_Events/QueueEntry)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
