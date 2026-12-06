---
title: ReceiveText()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/ReceiveText/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ReceiveText()

### Synopsis

Receive a Text Message on a channel.

### Since

16.24.0, 18.10.0, 19.2.0

### Description

Waits for *timeout* seconds on the current channel to receive text.

Result of transmission will be stored in the following variables:

- `RECEIVETEXTMESSAGE` - The received text message.
- `RECEIVETEXTSTATUS`

  - `SUCCESS` - Transmission succeeded.
  - `FAILURE` - Transmission failed or timed out.

    Example: Receive message on channel

    ```
    same => n,ReceiveText()
    same => n,NoOp(${RECEIVETEXTMESSAGE})
    ```

### Syntax

```
ReceiveText([timeout])
```

##### Arguments

- `timeout` - Time in seconds to wait for text. Default is 0 (forever).

### See Also

- [Dialplan Applications SendText](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/SendText)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
