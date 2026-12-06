---
title: ReceiveText() - [app_sendtext]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/ReceiveText/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ReceiveText() - [app\_sendtext]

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

- [Dialplan Applications SendText](/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/SendText)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
