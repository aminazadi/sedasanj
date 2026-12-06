---
title: CALLCOMPLETION() - [func_callcompletion]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/CALLCOMPLETION/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CALLCOMPLETION() - [func\_callcompletion]

### Synopsis

Get or set a call completion configuration parameter for a channel.

### Since

1.8.0

### Description

The CALLCOMPLETION function can be used to get or set a call completion configuration parameter for a channel. Note that setting a configuration parameter will only change the parameter for the duration of the call. For more information see *doc/AST.pdf*. For more information on call completion parameters, see *configs/ccss.conf.sample*.

### Syntax

```
CALLCOMPLETION(option)
```

##### Arguments

- `option` - The allowable options are:

  - `cc_agent_policy`
  - `cc_monitor_policy`
  - `cc_offer_timer`
  - `ccnr_available_timer`
  - `ccbs_available_timer`
  - `cc_recall_timer`
  - `cc_max_agents`
  - `cc_max_monitors`
  - `cc_callback_macro`
  - `cc_agent_dialstring`

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
