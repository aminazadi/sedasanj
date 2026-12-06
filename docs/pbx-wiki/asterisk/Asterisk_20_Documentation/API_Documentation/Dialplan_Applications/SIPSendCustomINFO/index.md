---
title: SIPSendCustomINFO() - [chan_sip]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/SIPSendCustomINFO/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SIPSendCustomINFO() - [chan\_sip]

### Synopsis

Send a custom INFO frame on specified channels.

### Description

SIPSendCustomINFO() allows you to send a custom INFO message on all active SIP channels or on channels with the specified User Agent. This application is only available if TEST\_FRAMEWORK is defined.

### Syntax

```
SIPSendCustomINFO(Data,[UserAgent])
```

##### Arguments

- `Data`
- `UserAgent`

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
