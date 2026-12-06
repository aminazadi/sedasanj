---
title: MinivmDelete()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/MinivmDelete/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MinivmDelete()

### Synopsis

Delete Mini-Voicemail voicemail messages.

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
