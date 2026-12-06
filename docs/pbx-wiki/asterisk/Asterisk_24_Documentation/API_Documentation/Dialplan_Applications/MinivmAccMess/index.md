---
title: MinivmAccMess() - [app_minivm]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/MinivmAccMess/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MinivmAccMess() - [app\_minivm]

### Synopsis

Record account specific messages.

### Since

1.6.1.0

### Description

This application is part of the Mini-Voicemail system, configured in *minivm.conf*.

Use this application to record account specific audio/video messages for busy, unavailable and temporary messages.

Account specific directories will be created if they do not exist.

- `MVM_ACCMESS_STATUS` - This is the result of the attempt to record the specified greeting.  
   FAILED is set if the file can't be created.

  - `SUCCESS`
  - `FAILED`

### Syntax

```
MinivmAccMess(username@domain,[options])
```

##### Arguments

- `mailbox`

  - `username` **required** - Voicemail username
  - `domain` **required** - Voicemail domain
- `options`

  - `u` - Record the 'unavailable' greeting.
  - `b` - Record the 'busy' greeting.
  - `t` - Record the temporary greeting.
  - `n` - Account name.

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
