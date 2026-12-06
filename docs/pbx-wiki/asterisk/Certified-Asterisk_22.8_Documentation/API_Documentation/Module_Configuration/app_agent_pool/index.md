---
title: 'app_agent_pool: Agent pool applications¶'
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Module_Configuration/app_agent_pool/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# app\_agent\_pool: Agent pool applications

This configuration documentation is for functionality provided by app\_agent\_pool.

## Overview

Note

Option changes take effect on agent login or after an agent disconnects from a call.

## Configuration File: agents.conf

### [global]: Unused, but reserved.

### [agent-id]: Configure an agent for the pool.

### Since

12.0.0

Note

Option changes take effect on agent login or after an agent disconnects from a call.

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| [acceptdtmf](#acceptdtmf) | String | # | false | DTMF key sequence the agent uses to acknowledge a call. | 12.0.0 |
| [ackcall](#ackcall) | Boolean | no | false | Enable to require the agent to acknowledge a call. | 12.0.0 |
| [autologoff](#autologoff) | Unsigned Integer | 0 | false | Time the agent has to acknowledge a call before being logged off. | 12.0.0 |
| [custom\_beep](#custom_beep) | String | beep | false | Sound file played to alert the agent when a call is present. | 12.4.0 |
| [fullname](#fullname) | String |  | false | A friendly name for the agent used in log messages. | 12.0.0 |
| [musiconhold](#musiconhold) | String | default | false | Music on hold class the agent listens to between calls. | 12.0.0 |
| [recordagentcalls](#recordagentcalls) | Boolean | no | false | Enable to automatically record calls the agent takes. | 12.0.0 |
| [wrapuptime](#wrapuptime) | Unsigned Integer | 0 | false | Minimum time the agent has between calls. | 12.0.0 |

#### Configuration Option Descriptions

##### acceptdtmf

Since: 12.0.0

Note

The option is overridden by **AGENTACCEPTDTMF** on agent login.

Note

The option is ignored unless the ackcall option is enabled.

Note

Option changes take effect on agent login or after an agent disconnects from a call.

##### ackcall

Since: 12.0.0

Enable to require the agent to give a DTMF acknowledgement when the agent receives a call.

Note

The option is overridden by **AGENTACKCALL** on agent login.

Note

Option changes take effect on agent login or after an agent disconnects from a call.

##### autologoff

Since: 12.0.0

Set how many seconds a call for the agent has to wait for the agent to acknowledge the call before the agent is automatically logged off. If set to zero then the call will wait forever for the agent to acknowledge.

Note

The option is overridden by **AGENTAUTOLOGOFF** on agent login.

Note

The option is ignored unless the ackcall option is enabled.

Note

Option changes take effect on agent login or after an agent disconnects from a call.

##### custom\_beep

Since: 12.4.0

Note

Option changes take effect on agent login or after an agent disconnects from a call.

##### fullname

Since: 12.0.0

Note

Option changes take effect on agent login or after an agent disconnects from a call.

##### musiconhold

Since: 12.0.0

Note

Option changes take effect on agent login or after an agent disconnects from a call.

##### recordagentcalls

Since: 12.0.0

Enable recording calls the agent takes automatically by invoking the automixmon DTMF feature when the agent connects to a caller. See *features.conf.sample* for information about the automixmon feature.

Note

Option changes take effect on agent login or after an agent disconnects from a call.

##### wrapuptime

Since: 12.0.0

Set the minimum amount of time in milliseconds after disconnecting a call before the agent can receive a new call.

Note

The option is overridden by **AGENTWRAPUPTIME** on agent login.

Note

Option changes take effect on agent login or after an agent disconnects from a call.

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
