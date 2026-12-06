---
title: QUEUE_MEMBER()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/QUEUE_MEMBER/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# QUEUE\_MEMBER()

### Synopsis

Provides a count of queue members based on the provided criteria, or updates a queue member's settings.

### Since

1.6.0

### Description

Allows access to queue counts [R] and member information [R/W].

queuename is required for all read operations.

interface is required for all member operations.

### Syntax

```
QUEUE_MEMBER([queuename,option[,interface]])
```

##### Arguments

- `queuename`
- `option`

  - `logged` - Returns the number of logged-in members for the specified queue.
  - `free` - Returns the number of logged-in members for the specified queue that either can take calls or are currently wrapping up after a previous call.
  - `ready` - Returns the number of logged-in members for the specified queue that are immediately available to answer a call.
  - `count` - Returns the total number of members for the specified queue.
  - `penalty` - Gets or sets queue member penalty. If *queuename* is not specified when setting the penalty then the penalty is set in all queues the interface is a member.
  - `paused` - Gets or sets queue member paused status. If *queuename* is not specified when setting the paused status then the paused status is set in all queues the interface is a member.
  - `ringinuse` - Gets or sets queue member ringinuse. If *queuename* is not specified when setting ringinuse then ringinuse is set in all queues the interface is a member.
- `interface`

### See Also

- [Dialplan Applications Queue](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Queue)
- [Dialplan Applications QueueLog](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/QueueLog)
- [Dialplan Applications AddQueueMember](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/AddQueueMember)
- [Dialplan Applications RemoveQueueMember](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/RemoveQueueMember)
- [Dialplan Applications PauseQueueMember](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/PauseQueueMember)
- [Dialplan Applications UnpauseQueueMember](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/UnpauseQueueMember)
- [Dialplan Functions QUEUE\_VARIABLES](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/QUEUE_VARIABLES)
- [Dialplan Functions QUEUE\_MEMBER](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/QUEUE_MEMBER)
- [Dialplan Functions QUEUE\_MEMBER\_COUNT](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/QUEUE_MEMBER_COUNT)
- [Dialplan Functions QUEUE\_EXISTS](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/QUEUE_EXISTS)
- [Dialplan Functions QUEUE\_GET\_CHANNEL](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/QUEUE_GET_CHANNEL)
- [Dialplan Functions QUEUE\_WAITING\_COUNT](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/QUEUE_WAITING_COUNT)
- [Dialplan Functions QUEUE\_MEMBER\_LIST](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/QUEUE_MEMBER_LIST)
- [Dialplan Functions QUEUE\_MEMBER\_PENALTY](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/QUEUE_MEMBER_PENALTY)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
