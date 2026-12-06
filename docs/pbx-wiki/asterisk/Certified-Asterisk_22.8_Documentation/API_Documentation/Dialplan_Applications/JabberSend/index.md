---
title: JabberSend() - [res_xmpp]¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/JabberSend/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# JabberSend() - [res\_xmpp]

### Synopsis

Sends an XMPP message to a buddy.

### Since

12.0.0

### Description

Sends the content of *message* as text message from the given *account* to the buddy identified by *jid*

The example below sends "Hello world" to *bob@domain.com* as an XMPP message from the account *asterisk*, configured in xmpp.conf.

Example: Send 'Hello world' to Bob

```
same => n,JabberSend(asterisk,bob@domain.com,Hello world)
```

### Syntax

```
JabberSend(account,jid,message)
```

##### Arguments

- `account` - The local named account to listen on (specified in xmpp.conf)
- `jid` - Jabber ID of the buddy to send the message to. It can be a bare JID (username@domain) or a full JID (username@domain/resource).
- `message` - The message to send.

### See Also

- [Dialplan Functions JABBER\_STATUS\_res\_xmpp](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/JABBER_STATUS_res_xmpp)
- [Dialplan Functions JABBER\_RECEIVE\_res\_xmpp](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/JABBER_RECEIVE_res_xmpp)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
