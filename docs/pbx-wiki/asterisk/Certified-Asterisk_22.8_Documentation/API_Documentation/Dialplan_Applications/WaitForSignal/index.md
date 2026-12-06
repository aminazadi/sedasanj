---
title: WaitForSignal()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/WaitForSignal/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# WaitForSignal()

### Synopsis

Waits for a named signal on a channel.

### Since

18.17.0, 20.2.0

### Description

Waits for *signaltimeout* seconds on the current channel to receive a signal with name *signalname*. Acts as a consumer in a simple message queue.

Result of signal wait will be stored in the following variables:

- `WAITFORSIGNALSTATUS`

  - `SIGNALED` - Signal was received.
  - `TIMEOUT` - Timed out waiting for signal.
  - `HANGUP` - Channel hung up before signal was received.
- `WAITFORSIGNALPAYLOAD` - Data payload attached to signal, if it exists

  Example: Wait for the workdone signal, indefinitely, and print out payload

  ```
  same => n,WaitForSignal(workdone)
  same => n,NoOp(Received: ${WAITFORSIGNALPAYLOAD})
  ```

### Syntax

```
WaitForSignal(signalname,[signaltimeout])
```

##### Arguments

- `signalname` - Name of signal to send.
- `signaltimeout` - Maximum time, in seconds, to wait for signal.

### See Also

- [Dialplan Applications Signal](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Signal)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
