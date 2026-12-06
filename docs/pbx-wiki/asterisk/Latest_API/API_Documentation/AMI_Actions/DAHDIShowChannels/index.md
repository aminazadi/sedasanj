---
title: DAHDIShowChannels - [chan_dahdi]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/AMI_Actions/DAHDIShowChannels/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DAHDIShowChannels - [chan\_dahdi]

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

This documentation was generated from Asterisk branch 23 using version GIT
