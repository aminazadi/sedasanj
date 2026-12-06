---
title: Echo()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/Echo/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Echo()

### Synopsis

Echo media, DTMF back to the calling party

### Description

Echos back any media or DTMF frames read from the calling channel back to itself. This will not echo CONTROL, MODEM, or NULL frames. Note: If '#' detected application exits.

This application does not automatically answer and should be preceeded by an application such as Answer() or Progress().

### Syntax

```
Echo()
```

##### Arguments

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
