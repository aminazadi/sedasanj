---
title: Echo() - [app_echo]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/Echo/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Echo() - [app\_echo]

### Synopsis

Echo media, DTMF back to the calling party

### Since

0.1.2

### Description

Echos back any media or DTMF frames read from the calling channel back to itself. This will not echo CONTROL, MODEM, or NULL frames. Note: If '#' detected application exits.

This application does not automatically answer and should be preceded by an application such as Answer() or Progress().

### Syntax

```
Echo()
```

##### Arguments

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
