---
title: StoreDTMF()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/StoreDTMF/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# StoreDTMF()

### Synopsis

Stores DTMF digits transmitted or received on a channel.

### Since

16.20.0, 18.6.0, 19.0.0

### Description

The StoreDTMF function can be used to obtain digits sent in the 'TX' or 'RX' direction of any channel.

The arguments are:

var\_name: Name of variable to which to append digits.

max\_digits: The maximum number of digits to store in the variable. Defaults to 0 (no maximum). After reading maximum digits, no more digits will be stored.

Example: Store digits in CDR variable

```
same => n,StoreDTMF(TX,CDR(digits))
```

Example: Store up to 24 digits

```
same => n,StoreDTMF(RX,testvar,24)
```

Example: Disable digit collection

```
same => n,StoreDTMF(remove)
```

### Syntax

```
StoreDTMF(direction)
```

##### Arguments

- `direction` - Must be 'TX' or 'RX' to store digits, or 'remove' to disable.

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
