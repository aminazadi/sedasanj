---
title: Events - [builtin]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AMI_Actions/Events/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Events - [builtin]

### Synopsis

Control Event Flow.

### Since

0.9.0

### Description

Enable/Disable sending of events to this manager client.

### Syntax

```
Action: Events
ActionID: <value>
EventMask: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `EventMask`

  - `on` - If all events should be sent.
  - `off` - If no events should be sent.
  - `system,call,log,...` - To select which flags events should have to be sent.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
