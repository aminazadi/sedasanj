---
title: QueueParams¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Events/QueueParams/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# QueueParams

### Synopsis

Raised in response to the QueueStatus action.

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

- [AMI Events QueueMember](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Events/QueueMember)
- [AMI Events QueueEntry](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Events/QueueEntry)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
