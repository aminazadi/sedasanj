---
title: SIPAddHeader()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/SIPAddHeader/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SIPAddHeader()

### Synopsis

Add a SIP header to the outbound call.

### Description

Adds a header to a SIP call placed with DIAL.

Remember to use the X-header if you are adding non-standard SIP headers, like 'X-Asterisk-Accountcode:'. Use this with care. Adding the wrong headers may jeopardize the SIP dialog.

Always returns '0'.

### Syntax

```
SIPAddHeader(Header:Content)
```

##### Arguments

- `Header`
- `Content`

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
