---
title: CallCompletionCancel() - [builtin]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/CallCompletionCancel/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CallCompletionCancel() - [builtin]

### Synopsis

Cancel call completion service

### Since

1.8.0

### Description

Cancel a Call Completion Request.

This application sets the following channel variables:

- `CC_CANCEL_RESULT` - This is the returned status of the cancel.

  - `SUCCESS`
  - `FAIL`
- `CC_CANCEL_REASON` - This is the reason the cancel failed.

  - `NO\_CORE\_INSTANCE`
  - `NOT\_GENERIC`
  - `UNSPECIFIED`

### Syntax

```
CallCompletionCancel()
```

##### Arguments

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
