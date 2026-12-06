---
title: QueueUpdate() - [app_queue]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/QueueUpdate/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# QueueUpdate() - [app\_queue]

### Synopsis

Writes to the queue\_log file for outbound calls and updates Realtime Data. Is used at h extension to be able to have all the parameters.

### Since

15.0.0

### Description

Allows you to write Outbound events into the queue log.

Example: Write outbound event into queue log

```
exten => h,1,QueueUpdate(${QUEUE}, ${UNIQUEID}, ${AGENT}, ${DIALSTATUS}, ${ANSWEREDTIME}, ${DIALEDTIME} | ${DIALEDNUMBER})
```

### Syntax

```
QueueUpdate(queuename,uniqueid,agent,status,talktime,[params])
```

##### Arguments

- `queuename`
- `uniqueid`
- `agent`
- `status`
- `talktime`
- `params`

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
