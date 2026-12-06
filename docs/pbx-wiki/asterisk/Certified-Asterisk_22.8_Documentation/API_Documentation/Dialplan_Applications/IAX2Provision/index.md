---
title: IAX2Provision()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/IAX2Provision/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
