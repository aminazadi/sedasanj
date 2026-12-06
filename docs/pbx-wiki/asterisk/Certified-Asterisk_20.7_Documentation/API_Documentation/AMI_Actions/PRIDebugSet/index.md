---
title: PRIDebugSet¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/PRIDebugSet/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PRIDebugSet

### Synopsis

Set PRI debug levels for a span

### Since

13.0.0

### Description

Equivalent to the CLI command "pri set debug  span ".

### Syntax

```
Action: PRIDebugSet
ActionID: <value>
Span: <value>
Level: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Span` - Which span to affect.
- `Level` - What debug level to set. May be a numerical value or a text value from the list below

  - `off`
  - `on`
  - `hex`
  - `intense`

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
