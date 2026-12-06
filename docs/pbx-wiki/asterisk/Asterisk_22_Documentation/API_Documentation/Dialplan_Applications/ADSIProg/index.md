---
title: ADSIProg() - [app_adsiprog]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/ADSIProg/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ADSIProg() - [app\_adsiprog]

### Synopsis

Load Asterisk ADSI Scripts into phone

### Since

0.1.12

### Description

This application programs an ADSI Phone with the given script

### Syntax

```
ADSIProg([script])
```

##### Arguments

- `script` - adsi script to use. If not given uses the default script *asterisk.adsi*

### See Also

- [Dialplan Applications GetCPEID](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/GetCPEID)
- {{adsi.conf}}

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
