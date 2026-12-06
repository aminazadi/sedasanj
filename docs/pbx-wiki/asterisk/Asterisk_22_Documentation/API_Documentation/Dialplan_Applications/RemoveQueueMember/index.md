---
title: RemoveQueueMember() - [app_queue]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/RemoveQueueMember/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# RemoveQueueMember() - [app\_queue]

### Synopsis

Dynamically removes queue members.

### Since

0.5.0

### Description

If the interface is *NOT* in the queue it will return an error.

This application sets the following channel variable upon completion:

- `RQMSTATUS`

  - `REMOVED`
  - `NOTINQUEUE`
  - `NOSUCHQUEUE`
  - `NOTDYNAMIC`

    Example: Remove queue member

    ```
    same => n,RemoveQueueMember(techsupport,SIP/3000)
    ```

### Syntax

```
RemoveQueueMember(queuename,[interface])
```

##### Arguments

- `queuename`
- `interface`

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
