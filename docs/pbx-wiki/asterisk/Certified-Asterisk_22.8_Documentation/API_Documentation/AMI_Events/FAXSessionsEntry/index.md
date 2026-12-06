---
title: FAXSessionsEntry¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/FAXSessionsEntry/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# FAXSessionsEntry

### Synopsis

A single list item for the FAXSessions AMI command

### Since

13.0.0

### Syntax

```
Event: FAXSessionsEntry
[ActionID: <value>]
Channel: <value>
Technology: <value>
SessionNumber: <value>
SessionType: <value>
Operation: <value>
State: <value>
Files: <value>
```

##### Arguments

- `ActionID`
- `Channel` - Name of the channel responsible for the FAX session
- `Technology` - The FAX technology that the FAX session is using
- `SessionNumber` - The numerical identifier for this particular session
- `SessionType` - FAX session passthru/relay type

  - `G.711`
  - `T.38`
- `Operation` - FAX session operation type

  - `gateway`
  - `V.21`
  - `send`
  - `receive`
  - `none`
- `State` - Current state of the FAX session

  - `Uninitialized`
  - `Initialized`
  - `Open`
  - `Active`
  - `Complete`
  - `Reserved`
  - `Inactive`
  - `Unknown`
- `Files` - File or list of files associated with this FAX session

### Class

REPORTING

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
