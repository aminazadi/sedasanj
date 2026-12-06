---
title: ExtensionState - [builtin]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Actions/ExtensionState/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ExtensionState - [builtin]

### Synopsis

Check Extension Status.

### Since

0.4.0

### Description

Report the extension state for given extension. If the extension has a hint, will use devicestate to check the status of the device connected to the extension.

Will return an 'Extension Status' message. The response will include the hint for the extension and the status.

### Syntax

```
Action: ExtensionState
ActionID: <value>
Exten: <value>
Context: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Exten` - Extension to check state on.
- `Context` - Context for extension.

### See Also

- [AMI Events ExtensionStatus](/Asterisk_24_Documentation/API_Documentation/AMI_Events/ExtensionStatus)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
