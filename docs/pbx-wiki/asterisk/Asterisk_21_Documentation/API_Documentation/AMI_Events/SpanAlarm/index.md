---
title: SpanAlarm¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/AMI_Events/SpanAlarm/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SpanAlarm

### Synopsis

Raised when an alarm is set on a DAHDI span.

### Since

12.0.0

### Syntax

```
Event: SpanAlarm
Span: <value>
Alarm: <value>
```

##### Arguments

- `Span` - The span on which the alarm occurred.
- `Alarm` - A textual description of the alarm that occurred.

### Class

SYSTEM

### Generated Version

This documentation was generated from Asterisk branch 21 using version GIT
