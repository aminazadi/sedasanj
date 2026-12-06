---
title: SendText - [builtin]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Actions/SendText/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SendText - [builtin]

### Synopsis

Sends a text message to channel. A content type can be optionally specified. If not set it is set to an empty string allowing a custom handler to default it as it sees fit.

### Since

1.6.0

### Description

Sends A Text Message to a channel while in a call.

### Syntax

```
Action: SendText
ActionID: <value>
Channel: <value>
Message: <value>
[Content-Type: <value>]
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Channel` - Channel to send message to.
- `Message` - Message to send.
- `Content-Type` - The type of content in the message

### See Also

- [Dialplan Applications SendText](/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/SendText)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
