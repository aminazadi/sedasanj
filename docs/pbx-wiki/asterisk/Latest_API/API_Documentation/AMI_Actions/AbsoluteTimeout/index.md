---
title: AbsoluteTimeout - [builtin]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/AMI_Actions/AbsoluteTimeout/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AbsoluteTimeout - [builtin]

### Synopsis

Set absolute timeout.

### Since

0.5.0

### Description

Hangup a channel after a certain time. Acknowledges set time with 'Timeout Set' message.

### Syntax

```
Action: AbsoluteTimeout
ActionID: <value>
Channel: <value>
Timeout: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Channel` - Channel name to hangup.
- `Timeout` - Maximum duration of the call (sec).

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
