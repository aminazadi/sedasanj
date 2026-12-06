---
title: AGI¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/AGI/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AGI

### Synopsis

Add an AGI command to execute by Async AGI.

### Since

1.6.0

### Description

Add an AGI command to the execute queue of the channel in Async AGI.

### Syntax

```
Action: AGI
ActionID: <value>
Channel: <value>
Command: <value>
CommandID: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Channel` - Channel that is currently in Async AGI.
- `Command` - Application to execute.
- `CommandID` - This will be sent back in CommandID header of AsyncAGI exec event notification.

### See Also

- [AMI Events AsyncAGIStart](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/AsyncAGIStart)
- [AMI Events AsyncAGIExec](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/AsyncAGIExec)
- [AMI Events AsyncAGIEnd](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/AsyncAGIEnd)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
