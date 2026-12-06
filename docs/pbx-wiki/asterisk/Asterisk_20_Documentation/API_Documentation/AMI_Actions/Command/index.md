---
title: Command - [builtin]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/Command/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Command - [builtin]

### Synopsis

Execute Asterisk CLI Command.

### Since

0.3.0

### Description

Run a CLI command.

### Syntax

```
Action: Command
ActionID: <value>
Command: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Command` - Asterisk CLI command to run.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
