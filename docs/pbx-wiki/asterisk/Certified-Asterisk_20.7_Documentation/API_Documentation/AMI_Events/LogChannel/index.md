---
title: LogChannel¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Events/LogChannel/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# LogChannel

### Synopsis

Raised when a logging channel is re-enabled after a reload operation.

### Syntax

```
Event: LogChannel
Channel: <value>
```

##### Arguments

- `Channel` - The name of the logging channel.

### Class

SYSTEM

### Synopsis

Raised when a logging channel is disabled.

### Syntax

```
Event: LogChannel
Channel: <value>
Enabled: <value>
Reason: <value>
```

##### Arguments

- `Channel` - The name of the logging channel.
- `Enabled`
- `Reason`

### Class

SYSTEM

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
