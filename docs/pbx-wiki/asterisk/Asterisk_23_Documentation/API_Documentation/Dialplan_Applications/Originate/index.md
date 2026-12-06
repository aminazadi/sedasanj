---
title: Originate() - [app_originate]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/Originate/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Originate() - [app\_originate]

### Synopsis

Originate a call.

### Since

1.6.1.0

### Description

This application originates an outbound call and connects it to a specified extension or application. This application will block until the outgoing call fails or gets answered, unless the async option is used. At that point, this application will exit with the status variable set and dialplan processing will continue.

This application sets the following channel variable before exiting:

- `ORIGINATE_STATUS` - This indicates the result of the call origination.

  - `FAILED`
  - `SUCCESS`
  - `BUSY`
  - `CONGESTION`
  - `HANGUP`
  - `RINGING`
  - `UNKNOWN` - In practice, you should never see this value. Please report it to the issue tracker if you ever see it.

### Syntax

```
Originate(tech_data,type,arg1,[arg2,[arg3,[timeout,[options]]]])
```

##### Arguments

- `tech_data` - Channel technology and data for creating the outbound channel. For example, SIP/1234.
- `type` - This should be 'app' or 'exten', depending on whether the outbound channel should be connected to an application or extension.
- `arg1` - If the type is 'app', then this is the application name. If the type is 'exten', then this is the context that the channel will be sent to.
- `arg2` - If the type is 'app', then this is the data passed as arguments to the application. If the type is 'exten', then this is the extension that the channel will be sent to.
- `arg3` - If the type is 'exten', then this is the priority that the channel is sent to. If the type is 'app', then this parameter is ignored.
- `timeout` - Timeout in seconds. Default is 30 seconds.
- `options`

  - `a` - Originate asynchronously. In other words, continue in the dialplan without waiting for the originated channel to answer.
  - `b(context^exten^priority)` - Before originating the outgoing call, Gosub to the specified location using the newly created channel.

    - `context`
    - `exten`
    - `priority (params )` **required**

      - `arg1[^arg1...]` **required**
      - `argN`
  - `B(context^exten^priority)` - Before originating the outgoing call, Gosub to the specified location using the current channel.

    - `context`
    - `exten`
    - `priority (params )` **required**

      - `arg1[^arg1...]` **required**
      - `argN`
  - `C` - Comma-separated list of codecs to use for this call. Default is 'slin'.
  - `c` - The caller ID number to use for the called channel. Default is the current channel's Caller ID number.
  - `n` - The caller ID name to use for the called channel. Default is the current channel's Caller ID name.
  - `v(var1)` - A series of channel variables to set on the destination channel.

    - `var1[^var1...]`

      - `name` **required**
      - `value` **required**

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
