---
title: PJSIP_RESPONSE_HEADER()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/PJSIP_RESPONSE_HEADER/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIP\_RESPONSE\_HEADER()

### Synopsis

Gets headers of 200 response from an outbound PJSIP channel.

### Since

16.28.0, 18.14.0, 19.6.0

### Description

PJSIP\_RESPONSE\_HEADER allows you to read specific SIP headers of 200 response from the outbound PJSIP channel.

Examples:

Example: Set 'somevar' to the value of the 'From' header

```
exten => 1,1,Set(somevar=${PJSIP_RESPONSE_HEADER(read,From)})
```

Example: Set 'via2' to the value of the 2nd 'Via' header

```
exten => 1,1,Set(via2=${PJSIP_RESPONSE_HEADER(read,Via,2)})
```

Example: Set 'xhdr' to the value of the 1sx X-header

```
exten => 1,1,Set(xhdr=${PJSIP_RESPONSE_HEADER(read,X-*,1)})
```

Note

If you call PJSIP\_RESPONSE\_HEADER in a normal dialplan context you'll be operating on the *caller's (incoming)* channel which may not be what you want. To operate on the *callee's (outgoing)* channel call PJSIP\_RESPONSE\_HEADER in a pre-connect handler.

Example: Usage on pre-connect handler

```
[handler]
exten => readheader,1,NoOp(PJSIP_RESPONSE_HEADER(read,X-MyHeader))
[somecontext]
exten => 1,1,Dial(PJSIP/${EXTEN},,U(handler^readheader^1))
```

### Syntax

```
PJSIP_RESPONSE_HEADER(action,name[,number])
```

##### Arguments

- `action`

  - `read` - Returns instance *number* of response header *name*.
- `name` - The *name* of the response header. A '*' can be appended to the *name* to iterate over all response headers \*beginning with* *name*.
- `number` - If there's more than 1 header with the same name, this specifies which header to read. If not specified, defaults to '1' meaning the first matching header.

### See Also

- [Dialplan Functions PJSIP\_RESPONSE\_HEADERS](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/PJSIP_RESPONSE_HEADERS)
- [Dialplan Functions PJSIP\_HEADER](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/PJSIP_HEADER)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
