---
title: AgentRequest()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/AgentRequest/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AgentRequest()

### Synopsis

Request an agent to connect with the channel.

### Since

12.0.0

### Description

Request an agent to connect with the channel. Failure to find, alert the agent, or acknowledge the call will continue in the dialplan with **AGENT\_STATUS** set.

AGENT\_STATUS enumeration values:

- `INVALID` - The specified agent is invalid.
- `NOT_LOGGED_IN` - The agent is not available.
- `BUSY` - The agent is on another call.
- `NOT_CONNECTED` - The agent did not connect with the call. The agent most likely did not acknowledge the call.
- `ERROR` - Alerting the agent failed.

### Syntax

```
AgentRequest(AgentId)
```

##### Arguments

- `AgentId`

### See Also

- [Dialplan Applications AgentLogin](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/AgentLogin)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
