---
title: RemoveQueueMember()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/RemoveQueueMember/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# RemoveQueueMember()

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
