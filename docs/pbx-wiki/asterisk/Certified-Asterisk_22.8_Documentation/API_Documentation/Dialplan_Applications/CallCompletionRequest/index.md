---
title: CallCompletionRequest()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/CallCompletionRequest/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CallCompletionRequest()

### Synopsis

Request call completion service for previous call

### Since

1.8.0

### Description

Request call completion service for a previously failed call attempt.

This application sets the following channel variables:

- `CC_REQUEST_RESULT` - This is the returned status of the request.

  - `SUCCESS`
  - `FAIL`
- `CC_REQUEST_REASON` - This is the reason the request failed.

  - `NO\_CORE\_INSTANCE`
  - `NOT\_GENERIC`
  - `TOO\_MANY\_REQUESTS`
  - `UNSPECIFIED`

### Syntax

```
CallCompletionRequest()
```

##### Arguments

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
