---
title: WAIT FOR DIGIT¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/wait_for_digit/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# WAIT FOR DIGIT

### Synopsis

Waits for a digit to be pressed.

### Since

0.4.0

### Description

Waits up to *timeout* milliseconds for channel to receive a DTMF digit. Returns '-1' on channel failure, '0' if no digit is received in the timeout, or the numerical value of the ascii of the digit if one is received. Use '-1' for the *timeout* value if you desire the call to block indefinitely.

### Syntax

```
WAIT FOR DIGIT TIMEOUT
```

##### Arguments

- `timeout`

### See Also

- [Dialplan Applications AGI](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
