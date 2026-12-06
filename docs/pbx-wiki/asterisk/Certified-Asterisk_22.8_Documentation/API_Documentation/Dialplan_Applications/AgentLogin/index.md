---
title: AgentLogin()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/AgentLogin/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AgentLogin()

### Synopsis

Login an agent.

### Since

12.0.0

### Description

Login an agent to the system. Any agent authentication is assumed to already be done by dialplan. While logged in, the agent can receive calls and will hear the sound file specified by the config option custom\_beep when a new call comes in for the agent. Login failures will continue in the dialplan with **AGENT\_STATUS** set.

Before logging in, you can setup on the real agent channel the CHANNEL(dtmf\_features) an agent will have when talking to a caller and you can setup on the channel running this application the CONNECTEDLINE() information the agent will see while waiting for a caller.

AGENT\_STATUS enumeration values:

- `INVALID` - The specified agent is invalid.
- `ALREADY_LOGGED_IN` - The agent is already logged in.

Note

The Agent:*AgentId* device state is available to monitor the status of the agent.

### Syntax

```
AgentLogin(AgentId,[options])
```

##### Arguments

- `AgentId`
- `options`

  - `s` - silent login - do not announce the login ok segment after agent logged on.

### See Also

- [Dialplan Applications Authenticate](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Authenticate)
- [Dialplan Applications Queue](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Queue)
- [Dialplan Applications AddQueueMember](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/AddQueueMember)
- [Dialplan Applications RemoveQueueMember](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/RemoveQueueMember)
- [Dialplan Applications PauseQueueMember](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/PauseQueueMember)
- [Dialplan Applications UnpauseQueueMember](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/UnpauseQueueMember)
- [Dialplan Functions AGENT](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/AGENT)
- [Dialplan Functions CHANNEL](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/CHANNEL)
- [Dialplan Functions CONNECTEDLINE](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/CONNECTEDLINE)
- {{agents.conf}}
- {{queues.conf}}

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
