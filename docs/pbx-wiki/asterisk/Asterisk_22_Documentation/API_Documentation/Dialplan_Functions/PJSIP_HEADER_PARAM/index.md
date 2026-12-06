---
title: PJSIP_HEADER_PARAM() - [res_pjsip_header_funcs]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/PJSIP_HEADER_PARAM/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIP\_HEADER\_PARAM() - [res\_pjsip\_header\_funcs]

### Synopsis

Get or set header/URI parameters on a PJSIP channel.

### Since

18.16.0, 20.1.0

### Description

PJSIP\_HEADER\_PARAM allows you to read or set parameters in a SIP header on a PJSIP channel.

Both URI parameters and header parameters can be read and set using this function. URI parameters appear in the URI (inside the <> in the header) while header parameters appear afterwards.

Note

If you call PJSIP\_HEADER\_PARAM in a normal dialplan context you'll be operating on the *caller's (incoming)* channel which may not be what you want. To operate on the *callee's (outgoing)* channel call PJSIP\_HEADER\_PARAM in a pre-dial handler.

Example: Set URI parameter in From header on outbound channel

```
[handler]
exten => addheader,1,Set(PJSIP_HEADER_PARAM(From,uri,isup-oli)=27)
same => n,Return()
[somecontext]
exten => 1,1,Dial(PJSIP/${EXTEN},,b(handler^addheader^1))
```

Example: Read URI parameter in From header on inbound channel

```
same => n,Set(value=${PJSIP_HEADER_PARAM(From,uri,isup-oli)})
```

### Syntax

```
PJSIP_HEADER_PARAM(header_name,parameter_type,parameter_name)
```

##### Arguments

- `header_name` - Header in which parameter should be read or set.  
   Currently, the only supported header is 'From'.
- `parameter_type` - The type of parameter to get or set.  
   Default is header parameter.

  - `header` - Header parameter.
  - `uri` - URI parameter.
- `parameter_name` - Name of parameter.

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
