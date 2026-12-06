---
title: PJSIPHangup()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/PJSIPHangup/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIPHangup()

### Synopsis

Hangup an incoming PJSIP channel with a SIP response code

### Since

18.21.0, 20.6.0, 21.1.0

### Description

Hangs up an incoming PJSIP channel and returns the specified SIP response code in the final response to the caller.

Warning

This function must be called BEFORE anything that might cause any other final (non 1XX) response to be sent. For example calling 'Answer()' or 'Playback' without the 'noanswer' option will cause the call to be answered and a final 200 response to be sent.

As with the 'Hangup' application, the dialplan will terminate after calling this function.

The cause code set on the channel will be translated to a standard ISDN cause code using the table defined in ast\_sip\_hangup\_sip2cause() in res\_pjsip.c

Example: Terminate call with 437 response code

```
same = n,PJSIPHangup(437)
```

Example: Terminate call with 437 response code using the response code name

```
same = n,PJSIPHangup(UNSUPPORTED_CERTIFICATE)
```

Example: Terminate call with 437 response code based on condition

```
same = n,ExecIf($[${SOMEVALUE} = ${SOME_BAD_VALUE}]?PJSIPHangup(437))
```

### Syntax

```
PJSIPHangup(Cause)
```

##### Arguments

- `Cause` - May be one of...

  - `Response code` - A numeric response code in the range 400 ->699
  - `Response code name` - A response code name from 'third-party/pjproject/source/pjsip/include/pjsip/sip\_msg.h' such as 'USE\_IDENTITY\_HEADER' or 'PJSIP\_SC\_USE\_IDENTITY\_HEADER'

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
