---
title: Stasis()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Stasis/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Stasis()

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
