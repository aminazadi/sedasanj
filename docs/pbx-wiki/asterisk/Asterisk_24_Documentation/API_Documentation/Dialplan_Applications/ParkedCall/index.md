---
title: ParkedCall() - [parking_applications]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/ParkedCall/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ParkedCall() - [parking\_applications]

### Synopsis

Retrieve a parked call.

### Since

12.0.0

### Description

Used to retrieve a parked call from a parking lot.

Note

If a parking lot's parkext option is set, then Parking lots will automatically create and manage dialplan extensions in the parking lot context. If that is the case then you will not need to manage parking extensions yourself, just include the parking context of the parking lot.

### Syntax

```
ParkedCall([parking_lot_name,[parking_space]])
```

##### Arguments

- `parking_lot_name` - Specify from which parking lot to retrieve a parked call.  
   The parking lot used is selected in the following order:

1. parking\_lot\_name option
2. **PARKINGLOT** variable
3. 'CHANNEL(parkinglot)' function (Possibly preset by the channel driver.)
4. Default parking lot.

- `parking_space` - Parking space to retrieve a parked call from. If not provided then the first available parked call in the parking lot will be retrieved.

### See Also

- [Dialplan Applications Park](/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/Park)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
