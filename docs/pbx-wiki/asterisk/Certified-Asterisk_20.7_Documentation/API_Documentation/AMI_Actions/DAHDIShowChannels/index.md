---
title: DAHDIShowChannels¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/DAHDIShowChannels/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DAHDIShowChannels

### Synopsis

Show status of DAHDI channels.

### Since

1.4.22

### Description

Similar to the CLI command "dahdi show channels".

### Syntax

```
Action: DAHDIShowChannels
ActionID: <value>
DAHDIChannel: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `DAHDIChannel` - Specify the specific channel number to show. Show all channels if zero or not present.

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
