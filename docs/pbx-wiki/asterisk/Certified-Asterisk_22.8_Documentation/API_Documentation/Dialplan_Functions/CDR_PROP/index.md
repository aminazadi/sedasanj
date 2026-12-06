---
title: CDR_PROP()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/CDR_PROP/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CDR\_PROP()

### Synopsis

Set a property on a channel's CDR.

### Since

12.0.0

### Description

This function sets a property on a channel's CDR. Properties alter the behavior of how the CDR operates for that channel.

### Syntax

```
CDR_PROP(name)
```

##### Arguments

- `name` - The property to set on the CDR.

  - `party_a` - Set this channel as the preferred Party A when channels are associated together.  
     Write-Only
  - `disable` - Setting to 1 will disable CDRs for this channel. Setting to 0 will enable CDRs for this channel.  
     Write-Only

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
