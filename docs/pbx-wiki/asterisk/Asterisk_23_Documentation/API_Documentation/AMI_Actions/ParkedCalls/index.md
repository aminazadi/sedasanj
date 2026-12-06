---
title: ParkedCalls - [parking_manager]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AMI_Actions/ParkedCalls/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ParkedCalls - [parking\_manager]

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

This documentation was generated from Asterisk branch 23 using version GIT
