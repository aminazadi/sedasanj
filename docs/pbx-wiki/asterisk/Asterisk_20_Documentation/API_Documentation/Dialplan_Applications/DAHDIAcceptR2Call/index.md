---
title: DAHDIAcceptR2Call() - [chan_dahdi]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/DAHDIAcceptR2Call/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DAHDIAcceptR2Call() - [chan\_dahdi]

### Synopsis

Accept an R2 call if its not already accepted (you still need to answer it)

### Since

1.6.1.0

### Description

This application will Accept the R2 call either with charge or no charge.

### Syntax

```
DAHDIAcceptR2Call(charge)
```

##### Arguments

- `charge` - Yes or No.  
   Whether you want to accept the call with charge or without charge.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
