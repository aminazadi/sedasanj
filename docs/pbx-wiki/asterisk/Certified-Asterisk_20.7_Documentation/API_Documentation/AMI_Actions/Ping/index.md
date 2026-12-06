---
title: Ping¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/Ping/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Ping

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
