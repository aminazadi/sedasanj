---
title: WaitEvent - [builtin]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/WaitEvent/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# WaitEvent - [builtin]

### Synopsis

Wait for an event to occur.

### Since

1.4.0

### Description

This action will elicit a 'Success' response. Whenever a manager event is queued. Once WaitEvent has been called on an HTTP manager session, events will be generated and queued.

### Syntax

```
Action: WaitEvent
ActionID: <value>
Timeout: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Timeout` - Maximum time (in seconds) to wait for events, '-1' means forever.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
