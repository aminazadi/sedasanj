---
title: AgentLogoff¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Events/AgentLogoff/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AgentLogoff

### Synopsis

Raised when an Agent has logged off.

### Syntax

```
Event: AgentLogoff
Agent: <value>
Logintime: <value>
```

##### Arguments

- `Agent` - Agent ID of the agent.
- `Logintime` - The number of seconds the agent was logged in.

### Class

AGENT

### See Also

- [AMI Events AgentLogin](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Events/AgentLogin)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
