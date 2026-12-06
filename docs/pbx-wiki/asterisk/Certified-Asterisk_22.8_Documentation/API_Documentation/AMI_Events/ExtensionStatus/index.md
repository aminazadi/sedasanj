---
title: ExtensionStatus¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/ExtensionStatus/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ExtensionStatus

### Synopsis

Raised when a hint changes due to a device state change.

### Since

18.26.0, 20.11.0, 21.6.0, 22.1.0

### Syntax

```
Event: ExtensionStatus
Exten: <value>
Context: <value>
Hint: <value>
Status: <value>
StatusText: <value>
```

##### Arguments

- `Exten` - Name of the extension.
- `Context` - Context that owns the extension.
- `Hint` - Hint set for the extension
- `Status` - Numerical value of the extension status. Extension status is determined by the combined device state of all items contained in the hint.

  - `-2` - The extension was removed from the dialplan.
  - `-1` - The extension's hint was removed from the dialplan.
  - `0` - Idle - Related device(s) are in an idle state.
  - `1` - InUse - Related device(s) are in active calls but may take more calls.
  - `2` - Busy - Related device(s) are in active calls and may not take any more calls.
  - `4` - Unavailable - Related device(s) are not reachable.
  - `8` - Ringing - Related device(s) are currently ringing.
  - `9` - InUse&Ringing - Related device(s) are currently ringing and in active calls.
  - `16` - Hold - Related device(s) are currently on hold.
  - `17` - InUse&Hold - Related device(s) are currently on hold and in active calls.
- `StatusText` - Text representation of 'Status'.

  - `Idle`
  - `InUse`
  - `Busy`
  - `Unavailable`
  - `Ringing`
  - `InUse&Ringing`
  - `Hold`
  - `InUse&Hold`
  - `Unknown` - Status does not match any of the above values.

### Class

CALL

### See Also

- [AMI Actions ExtensionState](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/ExtensionState)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
