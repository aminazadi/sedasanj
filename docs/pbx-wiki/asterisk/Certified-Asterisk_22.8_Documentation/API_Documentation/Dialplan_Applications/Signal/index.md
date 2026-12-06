---
title: Signal()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Signal/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Signal()

### Synopsis

Sends a signal to any waiting channels.

### Since

18.17.0, 20.2.0

### Description

Sends a named signal to any channels that may be waiting for one. Acts as a producer in a simple message queue.

- `SIGNALSTATUS`

  - `SUCCESS` - Signal was successfully sent to at least one listener for processing.
  - `FAILURE` - Signal could not be sent or nobody was listening for this signal.

    Example: Send a signal named workdone

    ```
    same => n,Signal(workdone,Work has completed)
    ```

### Syntax

```
Signal(signalname,[payload])
```

##### Arguments

- `signalname` - Name of signal to send.
- `payload` - Payload data to deliver.

### See Also

- [Dialplan Applications WaitForSignal](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/WaitForSignal)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
