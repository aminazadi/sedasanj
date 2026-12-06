---
title: Challenge - [builtin]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Actions/Challenge/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Challenge - [builtin]

### Synopsis

Generate Challenge for MD5 Auth.

### Since

0.4.0

### Description

Generate a challenge for MD5 authentication.

### Syntax

```
Action: Challenge
ActionID: <value>
AuthType: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `AuthType` - Digest algorithm to use in the challenge. Valid values are:

  - `MD5`

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
