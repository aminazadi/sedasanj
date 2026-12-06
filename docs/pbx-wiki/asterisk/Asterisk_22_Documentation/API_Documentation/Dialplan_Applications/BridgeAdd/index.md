---
title: BridgeAdd() - [app_bridgeaddchan]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/BridgeAdd/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# BridgeAdd() - [app\_bridgeaddchan]

### Synopsis

Join a bridge that contains the specified channel.

### Since

14.0.0

### Description

This application places the incoming channel into the bridge containing the specified channel. The specified channel only needs to be the prefix of a full channel name IE. 'PJSIP/cisco0001'.

This application sets the following channel variable upon completion:

- `BRIDGERESULT` - The result of the bridge attempt as a text string.

  - `SUCCESS`
  - `FAILURE`
  - `LOOP`
  - `NONEXISTENT`

### Syntax

```
BridgeAdd(channel)
```

##### Arguments

- `channel` - The current channel joins the bridge containing the channel identified by the channel name, channel name prefix, or channel uniqueid.

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
