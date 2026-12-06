---
title: ParkedCalls¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/ParkedCalls/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ParkedCalls

### Synopsis

List parked calls.

### Since

0.7.2

### Description

List parked calls.

### Syntax

```
Action: ParkedCalls
ActionID: <value>
ParkingLot: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `ParkingLot` - If specified, only show parked calls from the parking lot with this name.

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
