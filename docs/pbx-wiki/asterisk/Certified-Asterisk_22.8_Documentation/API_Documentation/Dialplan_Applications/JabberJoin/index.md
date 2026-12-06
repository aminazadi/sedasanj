---
title: JabberJoin() - [res_xmpp]¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/JabberJoin/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# JabberJoin() - [res\_xmpp]

### Synopsis

Join a chat room

### Since

12.0.0

### Description

Allows Asterisk to join a chat room.

### Syntax

```
JabberJoin(Jabber,RoomJID,[Nickname])
```

##### Arguments

- `Jabber` - Client or transport Asterisk uses to connect to Jabber.
- `RoomJID` - XMPP/Jabber JID (Name) of chat room.
- `Nickname` - The nickname Asterisk will use in the chat room.

  Note

  If a different nickname is supplied to an already joined room, the old nick will be changed to the new one.

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
