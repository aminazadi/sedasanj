---
title: JABBER_STATUS() - [res_xmpp]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/JABBER_STATUS/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# JABBER\_STATUS() - [res\_xmpp]

### Synopsis

Retrieves a buddy's status.

### Since

12.0.0

### Description

Retrieves the numeric status associated with the buddy identified by *jid*. The return value will be one of the following.

- `1` - Online
- `2` - Chatty
- `3` - Away
- `4` - Extended Away
- `5` - Do Not Disturb
- `6` - Offline
- `7` - Not In Roster

### Syntax

```
JABBER_STATUS(account,jid)
```

##### Arguments

- `account` - The local named account to listen on (specified in xmpp.conf)
- `jid` - Jabber ID of the buddy to receive message from. It can be a bare JID (username@domain) or a full JID (username@domain/resource).

### See Also

- [Dialplan Functions JABBER\_RECEIVE\_res\_xmpp](/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/JABBER_RECEIVE_res_xmpp)
- [Dialplan Applications JabberSend\_res\_xmpp](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/JabberSend_res_xmpp)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
