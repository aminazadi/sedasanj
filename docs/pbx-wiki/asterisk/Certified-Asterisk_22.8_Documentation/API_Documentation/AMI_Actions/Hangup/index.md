---
title: Hangup¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/Hangup/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Hangup

### Synopsis

Hangup channel.

### Since

0.2.0

### Description

Hangup a channel.

### Syntax

```
Action: Hangup
ActionID: <value>
Channel: <value>
Cause: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Channel` - The exact channel name to be hungup, or to use a regular expression, set this parameter to: /regex/  
   Example exact channel: SIP/provider-0000012a  
   Example regular expression: /^SIP/provider-.\*$/
- `Cause` - Numeric hangup cause.

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
