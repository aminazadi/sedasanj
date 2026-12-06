---
title: DialplanExtensionAdd¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/DialplanExtensionAdd/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DialplanExtensionAdd

### Synopsis

Add an extension to the dialplan

### Since

13.0.0

### Description

### Syntax

```
Action: DialplanExtensionAdd
ActionID: <value>
Context: <value>
Extension: <value>
Priority: <value>
Application: <value>
[ApplicationData: <value>]
[Replace: <value>]
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Context` - Context where the extension will be created. The context will be created if it does not already exist.
- `Extension` - Name of the extension that will be created (may include callerid match by separating with '/')
- `Priority` - Priority being added to this extension. Must be either 'hint' or a numerical value.
- `Application` - The application to use for this extension at the requested priority
- `ApplicationData` - Arguments to the application.
- `Replace` - If set to 'yes', '1', 'true' or any of the other values we evaluate as true, then if an extension already exists at the requested context, extension, and priority it will be overwritten. Otherwise, the existing extension will remain and the action will fail.

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
