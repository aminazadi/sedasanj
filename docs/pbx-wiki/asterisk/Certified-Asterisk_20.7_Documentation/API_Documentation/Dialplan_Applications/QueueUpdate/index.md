---
title: QueueUpdate()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/QueueUpdate/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# QueueUpdate()

### Synopsis

Writes to the queue\_log file for outbound calls and updates Realtime Data. Is used at h extension to be able to have all the parameters.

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
