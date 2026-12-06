---
title: PJSIPNotify - [res_pjsip_notify]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Actions/PJSIPNotify/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIPNotify - [res\_pjsip\_notify]

### Synopsis

Send a NOTIFY to either an endpoint, an arbitrary URI, or inside a SIP dialog.

### Since

12.0.0

### Description

Sends a NOTIFY to an endpoint, an arbitrary URI, or inside a SIP dialog.

All parameters for this event must be specified in the body of this requestvia multiple 'Variable: name=value' sequences.

Note

One (and only one) of 'Endpoint', 'URI', or 'Channel' must be specified. If 'URI' is used, the default outbound endpoint will be used to send the message. If the default outbound endpoint isn't configured, this command can not send to an arbitrary URI.

### Syntax

```
Action: PJSIPNotify
ActionID: <value>
[Endpoint: <value>]
[URI: <value>]
[channel: <value>]
[Option: <value>]
[Variable: <value>]
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Endpoint` - The endpoint to which to send the NOTIFY.
- `URI` - Abritrary URI to which to send the NOTIFY.
- `channel` - Channel name to send the NOTIFY. Must be a PJSIP channel.
- `Option` - The config section name from 'pjsip\_notify.conf' to use.  
   One of Option or Variable must be specified.
- `Variable` - Appends variables as headers/content to the NOTIFY. If the variable is named 'Content', then the value will compose the body of the message if another variable sets 'Content-Type'. *name*=*value*  
   One of Option or Variable must be specified.

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
