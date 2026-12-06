---
title: IAX2Provision()¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/IAX2Provision/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# IAX2Provision()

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

This documentation was generated from Asterisk branch 21 using version GIT
