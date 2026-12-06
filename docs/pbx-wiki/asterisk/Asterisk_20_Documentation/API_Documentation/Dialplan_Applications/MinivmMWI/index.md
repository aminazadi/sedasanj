---
title: MinivmMWI() - [app_minivm]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/MinivmMWI/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MinivmMWI() - [app\_minivm]

### Synopsis

Send Message Waiting Notification to subscriber(s) of mailbox.

### Since

1.6.1.0

### Description

This application is part of the Mini-Voicemail system, configured in *minivm.conf*.

MinivmMWI is used to send message waiting indication to any devices whose channels have subscribed to the mailbox passed in the first parameter.

### Syntax

```
MinivmMWI(username@domain,urgent,new,old)
```

##### Arguments

- `mailbox`

  - `username` **required** - Voicemail username
  - `domain` **required** - Voicemail domain
- `urgent` - Number of urgent messages in mailbox.
- `new` - Number of new messages in mailbox.
- `old` - Number of old messages in mailbox.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
