---
title: IAX2Provision() - [chan_iax2]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/IAX2Provision/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# IAX2Provision() - [chan\_iax2]

### Synopsis

Provision a calling IAXy with a given template.

### Since

1.6.1.0

### Description

Provisions the calling IAXy (assuming the calling entity is in fact an IAXy) with the given *template*. Returns '-1' on error or '0' on success.

### Syntax

```
IAX2Provision([template])
```

##### Arguments

- `template` - If not specified, defaults to 'default'.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
