---
title: AgentLogoff¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/AgentLogoff/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AgentLogoff

### Synopsis

Sets an agent as no longer logged in.

### Since

1.2.0

### Description

Sets an agent as no longer logged in.

### Syntax

```
Action: AgentLogoff
ActionID: <value>
Agent: <value>
Soft: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Agent` - Agent ID of the agent to log off.
- `Soft` - Set to 'true' to not hangup existing calls.

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
