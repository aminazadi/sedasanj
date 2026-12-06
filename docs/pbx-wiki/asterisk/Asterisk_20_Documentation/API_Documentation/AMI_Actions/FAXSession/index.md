---
title: FAXSession - [res_fax]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/FAXSession/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# FAXSession - [res\_fax]

### Synopsis

Responds with a detailed description of a single FAX session

### Since

13.0.0

### Description

Provides details about a specific FAX session. The response will include a common subset of the output from the CLI command 'fax show session ' for each technology. If the FAX technolgy used by this session does not include a handler for FAXSession, then this action will fail.

### Syntax

```
Action: FAXSession
ActionID: <value>
SessionNumber: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `SessionNumber` - The session ID of the fax the user is interested in.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
