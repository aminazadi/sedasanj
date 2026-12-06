---
title: QueueWithdrawCaller - [app_queue]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/QueueWithdrawCaller/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# QueueWithdrawCaller - [app\_queue]

### Synopsis

Request to withdraw a caller from the queue back to the dialplan.

### Since

19.3.0, 18.11.0, 16.25.0

### Description

### Syntax

```
Action: QueueWithdrawCaller
ActionID: <value>
Queue: <value>
Caller: <value>
[WithdrawInfo: <value>]
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Queue` - The name of the queue to take action on.
- `Caller` - The caller (channel) to withdraw from the queue.
- `WithdrawInfo` - Optional info to store. If the call is successfully withdrawn from the queue, this information will be available in the QUEUE\_WITHDRAW\_INFO variable.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
