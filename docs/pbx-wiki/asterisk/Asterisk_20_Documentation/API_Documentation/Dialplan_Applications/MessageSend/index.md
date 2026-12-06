---
title: MessageSend() - [builtin]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/MessageSend/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MessageSend() - [builtin]

### Synopsis

Send a text message.

### Since

10.0.0

### Description

Send a text message. The body of the message that will be sent is what is currently set to 'MESSAGE(body)'. This may he come from an incoming message. The technology chosen for sending the message is determined based on a prefix to the 'destination' parameter.

This application sets the following channel variables:

- `MESSAGE_SEND_STATUS` - This is the message delivery status returned by this application.

  - `INVALID\_PROTOCOL` - No handler for the technology part of the URI was found.
  - `INVALID\_URI` - The protocol handler reported that the URI was not valid.
  - `SUCCESS` - Successfully passed on to the protocol handler, but delivery has not necessarily been guaranteed.
  - `FAILURE` - The protocol handler reported that it was unable to deliver the message for some reason.

### Syntax

```
MessageSend(destination,[from,[to]])
```

##### Arguments

- `destination` - A To URI for the message.

  - **Technology: PJSIP** - [res\_pjsip\_messaging]  
     The 'destination' parameter is used to construct the Request URI for an outgoing message. It can be in one of the following formats, all prefixed with the 'pjsip:' message tech.

    - `endpoint` - Request URI comes from the endpoint's default aor and contact.
    - `endpoint/aor` - Request URI comes from the specific aor/contact.
    - `endpoint@domain` - Request URI from the endpoint's default aor and contact. The domain is discarded.  
         
       These all use the endpoint to send the message with the specified URI:
    - `endpoint/<sip[s]:host>>`
    - `endpoint/<sip[s]:user@host>`
    - `endpoint/"display name" <sip[s]:host>`
    - `endpoint/"display name" <sip[s]:user@host>`
    - `endpoint/sip[s]:host`
    - `endpoint/sip[s]:user@host`
    - `endpoint/host`
    - `endpoint/user@host`   
       These all use the default endpoint to send the message with the specified URI:
    - `<sip[s]:host>`
    - `<sip[s]:user@host>`
    - `"display name" <sip[s]:host>`
    - `"display name" <sip[s]:user@host>`
    - `sip[s]:host`
    - `sip[s]:user@host`   
       These use the default endpoint to send the message with the specified host:
    - `host`
    - `user@host`   
       This form is similar to a dialstring:
    - `PJSIP/user@endpoint`   
       You still need to prefix the destination with the 'pjsip:' message technology prefix. For example: 'pjsip:PJSIP/8005551212@myprovider'. The endpoint contact's URI will have the 'user' inserted into it and will become the Request URI. If the contact URI already has a user specified, it will be replaced.
  - **Technology: SIP** - [chan\_sip]  
     Specifying a prefix of 'sip:' will send the message as a SIP MESSAGE request.
  - **Technology: XMPP** - [res\_xmpp]  
     Specifying a prefix of 'xmpp:' will send the message as an XMPP chat message.
- `from` - A From URI for the message if needed for the message technology being used to send this message. This can be a SIP(S) URI, such as 'Alice [sip:alice@atlanta.com](mailto:sip:alice@atlanta.com)', or a string in the format 'alice@atlanta.com'. This will override a 'from' specified using the MESSAGE dialplan function or the 'from' that may have been on an incoming message.

  - **Technology: PJSIP** - [res\_pjsip\_messaging]  
     The 'from' parameter is used to specity the 'From:' header in the outgoing SIP MESSAGE. It will override the value specified in MESSAGE(from) which itself will override any 'from' value from an incoming SIP MESSAGE.
  - **Technology: SIP** - [chan\_sip]  
     The 'from' parameter can be a configured peer name or in the form of "display-name" .
  - **Technology: XMPP** - [res\_xmpp]  
     Specifying a prefix of 'xmpp:' will specify the account defined in 'xmpp.conf' to send the message from. Note that this field is required for XMPP messages.
- `to` - A To URI for the message if needed for the message technology being used to send this message. This can be a SIP(S) URI, such as 'Alice [sip:alice@atlanta.com](mailto:sip:alice@atlanta.com)', or a string in the format 'alice@atlanta.com'. This will override a 'to' specified using the MESSAGE dialplan function or the 'to' that may have been on an incoming message.

  - **Technology: PJSIP** - [res\_pjsip\_messaging]  
     The 'to' parameter is used to specity the 'To:' header in the outgoing SIP MESSAGE. It will override the value specified in MESSAGE(to) which itself will override any 'to' value from an incoming SIP MESSAGE.
  - **Technology: SIP** - [chan\_sip]  
     Ignored
  - **Technology: XMPP** - [res\_xmpp]  
     Ignored

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
