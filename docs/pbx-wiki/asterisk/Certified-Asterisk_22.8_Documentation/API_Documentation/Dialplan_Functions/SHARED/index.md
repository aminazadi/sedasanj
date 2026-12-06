---
title: SHARED()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/SHARED/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SHARED()

### Synopsis

Gets or sets the shared variable specified.

### Since

1.6.0

### Description

Implements a shared variable area, in which you may share variables between channels.

The variables used in this space are separate from the general namespace of the channel and thus **SHARED(foo)** and **foo** represent two completely different variables, despite sharing the same name.

Finally, realize that there is an inherent race between channels operating at the same time, fiddling with each others' internal variables, which is why this special variable namespace exists; it is to remind you that variables in the SHARED namespace may change at any time, without warning. You should therefore take special care to ensure that when using the SHARED namespace, you retrieve the variable and store it in a regular channel variable before using it in a set of calculations (or you might be surprised by the result).

### Syntax

```
SHARED(varname,channel)
```

##### Arguments

- `varname` - Variable name
- `channel` - If not specified will default to current channel. It is the complete channel name: 'SIP/12-abcd1234' or the prefix only 'SIP/12'.

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
