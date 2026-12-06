---
title: QueueEntry - [app_queue]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AMI_Events/QueueEntry/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# QueueEntry - [app\_queue]

### Synopsis

Raised in response to the QueueStatus action.

### Since

16.24.0, 18.10.0, 19.2.0

### Syntax

```
Event: QueueEntry
Queue: <value>
Position: <value>
Channel: <value>
Uniqueid: <value>
CallerIDNum: <value>
CallerIDName: <value>
ConnectedLineNum: <value>
ConnectedLineName: <value>
Wait: <value>
Priority: <value>
```

##### Arguments

- `Queue` - The name of the queue.
- `Position` - The caller's position within the queue.
- `Channel` - The name of the caller's channel.
- `Uniqueid` - The unique ID of the channel.
- `CallerIDNum` - The Caller ID number.
- `CallerIDName` - The Caller ID name.
- `ConnectedLineNum` - The bridged party's number.
- `ConnectedLineName` - The bridged party's name.
- `Wait` - The caller's wait time.
- `Priority` - The caller's priority within the queue.

### Class

AGENT

### See Also

- [AMI Events QueueParams](/Asterisk_23_Documentation/API_Documentation/AMI_Events/QueueParams)
- [AMI Events QueueMember](/Asterisk_23_Documentation/API_Documentation/AMI_Events/QueueMember)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
