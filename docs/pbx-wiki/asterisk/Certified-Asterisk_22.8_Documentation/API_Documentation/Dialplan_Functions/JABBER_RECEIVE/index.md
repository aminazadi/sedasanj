---
title: JABBER_RECEIVE() - [res_xmpp]¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/JABBER_RECEIVE/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# JABBER\_RECEIVE() - [res\_xmpp]

### Synopsis

Reads XMPP messages.

### Since

12.0.0

### Description

Receives a text message on the given *account* from the buddy identified by *jid* and returns the contents.

The example below returns an XMPP message sent from *bob@domain.com* (or nothing in case of a time out), to the *asterisk* XMPP account configured in xmpp.conf.

Example: Receive a message

```
same => n,Set(msg=${JABBER_RECEIVE(asterisk,bob@domain.com)})
```

### Syntax

```
JABBER_RECEIVE(account,jid,timeout)
```

##### Arguments

- `account` - The local named account to listen on (specified in xmpp.conf)
- `jid` - Jabber ID of the buddy to receive message from. It can be a bare JID (username@domain) or a full JID (username@domain/resource).
- `timeout` - In seconds, defaults to '20'.

### See Also

- [Dialplan Functions JABBER\_STATUS\_res\_xmpp](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/JABBER_STATUS_res_xmpp)
- [Dialplan Applications JabberSend\_res\_xmpp](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/JabberSend_res_xmpp)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
