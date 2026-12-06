---
title: ParkAndAnnounce()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/ParkAndAnnounce/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ParkAndAnnounce()

### Synopsis

Park and Announce.

### Since

12.0.0

### Description

Park a call into the parkinglot and announce the call to another channel.

The variable **PARKEDAT** will contain the parking extension into which the call was placed. Use with the Local channel to allow the dialplan to make use of this information.

### Syntax

```
ParkAndAnnounce([parking_lot_name,[options,announce:[announce1[:...]],]]dial)
```

##### Arguments

- `parking_lot_name` - Specify in which parking lot to park a call.  
   The parking lot used is selected in the following order:

1. parking\_lot\_name option to this application
2. **PARKINGLOT** variable
3. 'CHANNEL(parkinglot)' function (Possibly preset by the channel driver.)
4. Default parking lot.

- `options` - A list of options for this parked call.

  - `r` - Send ringing instead of MOH to the parked call.
  - `R` - Randomize the selection of a parking space.
  - `c(context,extension,priority)` - If the parking times out, go to this place in the dialplan instead of where the parking lot defines the call should go.

    - `context`
    - `extension`
    - `priority` **required**
  - `t(duration)` - Use a timeout of 'duration' seconds instead of the timeout specified by the parking lot.

    - `duration` **required**
- `announce_template`

  - `announce` **required** - Colon-separated list of files to announce. The word 'PARKED' will be replaced by a say\_digits of the extension in which the call is parked.
  - `announce1[,announce1...]`
- `dial` - The app\_dial style resource to call to make the announcement. Console/dsp calls the console.

### See Also

- [Dialplan Applications Park](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Park)
- [Dialplan Applications ParkedCall](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/ParkedCall)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
