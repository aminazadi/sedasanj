---
title: PJSIPNotify()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/PJSIPNotify/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIPNotify()

### Synopsis

Send a NOTIFY to either an arbitrary URI, or inside a SIP dialog.

### Since

18.25.0, 20.10.0, 21.5.0

### Description

Sends a NOTIFY to a specified URI, or if none provided, within the current SIP dialog for the current channel. The content can either be set to either an entry configured in pjsip\_notify.conf or specified as a list of key value pairs.

Warning

To send a NOTIFY to a specified URI, a default\_outbound\_endpoint must be configured. This endpoint determines the message contact.

Example: Send a NOTIFY with Event and X-Data headers in current dialog

```
same = n,PJSIPNotify(,&Event=Test&X-Data=Fun)
```

Example: Send a preconfigured NOTIFY force-answer defined in pjsip\_notify.conf in current dialog

```
same = n,PJSIPNotify(,force-answer)
```

Example: Send a NOTIFY to <sip:bob@127.0.0.1:5260> with Test Event and X-Data headers

```
same = n,PJSIPNotify(<sip:bob@127.0.0.1:5260>,&Event=Test&X-Data=Fun)
```

Example: Send a NOTIFY to <sip:bob@127.0.0.1:5260> with Custom Event and message body

```
same = n,PJSIPNotify(<sip:bob@127.0.0.1:5260>,&Event=Custom&Content-type=application/voicemail&Content=check-messages&Content=)
```

### Syntax

```
PJSIPNotify([to,]content)
```

##### Arguments

- `to` - Arbitrary URI to which to send the NOTIFY. If none is specified, send inside the SIP dialog for the current channel.
- `content` - Either an option pre-configured in pjsip\_notify.conf or a list of headers and body content to send in the NOTIFY.

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
