---
title: MESSAGE_DATA()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/MESSAGE_DATA/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MESSAGE\_DATA()

### Synopsis

Read or write custom data attached to a message.

### Since

10.0.0

### Description

This function will read from or write a value to a text message. It is used both to read the data out of an incoming message, as well as modify a message that will be sent outbound.

Note

If you want to set an outbound message to carry data in the current message, do Set(MESSAGE\_DATA( *key*)=${MESSAGE\_DATA(*key*)}).

### Syntax

```
MESSAGE_DATA(argument)
```

##### Arguments

- `argument` - Field of the message to get or set.

### See Also

- [Dialplan Applications MessageSend](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/MessageSend)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
