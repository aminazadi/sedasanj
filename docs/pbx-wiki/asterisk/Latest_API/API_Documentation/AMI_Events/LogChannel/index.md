---
title: LogChannel - [builtin]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/AMI_Events/LogChannel/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# LogChannel - [builtin]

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

This documentation was generated from Asterisk branch 23 using version GIT
