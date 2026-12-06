---
title: ADSIProg()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/ADSIProg/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ADSIProg()

### Synopsis

Load Asterisk ADSI Scripts into phone

### Description

This application programs an ADSI Phone with the given script

### Syntax

```
ADSIProg([script])
```

##### Arguments

- `script` - adsi script to use. If not given uses the default script *asterisk.adsi*

### See Also

- [Dialplan Applications GetCPEID](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/GetCPEID)
- {{adsi.conf}}

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
