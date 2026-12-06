---
title: AGENT()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/AGENT/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AGENT()

### Synopsis

Gets information about an Agent

### Description

### Syntax

```
AGENT(AgentId:item)
```

##### Arguments

- `AgentId`
- `item` - The valid items to retrieve are:

  - `status` - (default) The status of the agent (LOGGEDIN | LOGGEDOUT)
  - `password` - Deprecated. The dialplan handles any agent authentication.
  - `name` - The name of the agent
  - `mohclass` - MusicOnHold class
  - `channel` - The name of the active channel for the Agent (AgentLogin)
  - `fullchannel` - The untruncated name of the active channel for the Agent (AgentLogin)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
