---
title: PRIShowSpans¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/AMI_Actions/PRIShowSpans/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PRIShowSpans

### Synopsis

Show status of PRI spans.

### Since

10.0.0

### Description

Similar to the CLI command "pri show spans".

### Syntax

```
Action: PRIShowSpans
ActionID: <value>
Span: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Span` - Specify the specific span to show. Show all spans if zero or not present.

### Generated Version

This documentation was generated from Asterisk branch 21 using version GIT
