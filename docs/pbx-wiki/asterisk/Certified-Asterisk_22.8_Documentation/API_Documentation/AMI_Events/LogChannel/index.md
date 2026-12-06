---
title: LogChannel¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/LogChannel/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# LogChannel

### Synopsis

Raised when a logging channel is re-enabled after a reload operation.

### Since

16.24.0, 18.10.0, 19.2.0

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

### Since

16.24.0, 18.10.0, 19.2.0

### Syntax

```
Event: LogChannel
Channel: <value>
```

##### Arguments

- `Channel` - The name of the logging channel.

### Class

SYSTEM

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
