---
title: AgentLogoff - [app_agent_pool]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AMI_Actions/AgentLogoff/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AgentLogoff - [app\_agent\_pool]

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

This documentation was generated from Asterisk branch 22 using version GIT
