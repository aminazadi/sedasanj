---
title: AGENT() - [app_agent_pool]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/AGENT/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AGENT() - [app\_agent\_pool]

### Synopsis

Gets information about an Agent

### Since

12.0.0

### Description

### Syntax

```
AGENT(AgentId:item)
```

##### Arguments

- `AgentId`
- `item` - The valid items to retrieve are:

  - `status` - (default) The status of the agent (LOGGEDIN | LOGGEDOUT)
  - `name` - The name of the agent
  - `mohclass` - MusicOnHold class
  - `channel` - The name of the active channel for the Agent (AgentLogin)
  - `fullchannel` - The untruncated name of the active channel for the Agent (AgentLogin)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
