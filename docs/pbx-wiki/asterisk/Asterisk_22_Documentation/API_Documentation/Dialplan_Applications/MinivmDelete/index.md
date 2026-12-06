---
title: MinivmDelete() - [app_minivm]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/MinivmDelete/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MinivmDelete() - [app\_minivm]

### Synopsis

Delete Mini-Voicemail voicemail messages.

### Since

1.6.1.0

### Description

This application is part of the Mini-Voicemail system, configured in *minivm.conf*.

It deletes voicemail file set in MVM\_FILENAME or given filename.

- `MVM_DELETE_STATUS` - This is the status of the delete operation.

  - `SUCCESS`
  - `FAILED`

### Syntax

```
MinivmDelete(filename)
```

##### Arguments

- `filename` - File to delete

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
