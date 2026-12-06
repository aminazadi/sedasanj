---
title: Ping - [builtin]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/Ping/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Ping - [builtin]

### Synopsis

Keepalive command.

### Since

0.2.0

### Description

A 'Ping' action will elicit a 'Pong' response. Used to keep the manager connection open.

### Syntax

```
Action: Ping
ActionID: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
