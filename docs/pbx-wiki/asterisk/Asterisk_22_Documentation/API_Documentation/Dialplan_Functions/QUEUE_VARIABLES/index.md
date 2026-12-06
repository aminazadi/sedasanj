---
title: QUEUE_VARIABLES() - [app_queue]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/QUEUE_VARIABLES/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# QUEUE\_VARIABLES() - [app\_queue]

### Synopsis

Return Queue information in variables.

### Since

1.6.0

### Description

Makes the following queue variables available.

Returns '0' if queue is found and setqueuevar is defined, '-1' otherwise.

### Syntax

```
QUEUE_VARIABLES(queuename)
```

##### Arguments

- `queuename`

  - `QUEUEMAX` - Maximum number of calls allowed.
  - `QUEUESTRATEGY` - The strategy of the queue.
  - `QUEUECALLS` - Number of calls currently in the queue.
  - `QUEUEHOLDTIME` - Current average hold time.
  - `QUEUECOMPLETED` - Number of completed calls for the queue.
  - `QUEUEABANDONED` - Number of abandoned calls.
  - `QUEUESRVLEVEL` - Queue service level.
  - `QUEUESRVLEVELPERF` - Current service level performance.

### See Also

- [Dialplan Applications Queue](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/Queue)
- [Dialplan Applications QueueLog](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/QueueLog)
- [Dialplan Applications AddQueueMember](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/AddQueueMember)
- [Dialplan Applications RemoveQueueMember](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/RemoveQueueMember)
- [Dialplan Applications PauseQueueMember](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/PauseQueueMember)
- [Dialplan Applications UnpauseQueueMember](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/UnpauseQueueMember)
- [Dialplan Functions QUEUE\_VARIABLES](/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/QUEUE_VARIABLES)
- [Dialplan Functions QUEUE\_MEMBER](/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/QUEUE_MEMBER)
- [Dialplan Functions QUEUE\_MEMBER\_COUNT](/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/QUEUE_MEMBER_COUNT)
- [Dialplan Functions QUEUE\_EXISTS](/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/QUEUE_EXISTS)
- [Dialplan Functions QUEUE\_GET\_CHANNEL](/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/QUEUE_GET_CHANNEL)
- [Dialplan Functions QUEUE\_WAITING\_COUNT](/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/QUEUE_WAITING_COUNT)
- [Dialplan Functions QUEUE\_MEMBER\_LIST](/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/QUEUE_MEMBER_LIST)
- [Dialplan Functions QUEUE\_MEMBER\_PENALTY](/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/QUEUE_MEMBER_PENALTY)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
