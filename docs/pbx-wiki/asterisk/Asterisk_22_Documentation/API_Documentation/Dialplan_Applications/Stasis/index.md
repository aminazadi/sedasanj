---
title: Stasis() - [app_stasis]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/Stasis/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Stasis() - [app\_stasis]

### Synopsis

Invoke an external Stasis application.

### Since

12.0.0

### Description

Invoke a Stasis application.

This application will set the following channel variable upon completion:

- `STASISSTATUS` - This indicates the status of the execution of the Stasis application.

  - `SUCCESS` - The channel has exited Stasis without any failures in Stasis.
  - `FAILED` - A failure occurred when executing the Stasis The app registry is not instantiated; The app application. Some (not all) possible reasons for this: requested is not registered; The app requested is not active; Stasis couldn't send a start message.

### Syntax

```
Stasis(app_name,[args])
```

##### Arguments

- `app_name` - Name of the application to invoke.
- `args` - Optional comma-delimited arguments for the application invocation.

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
