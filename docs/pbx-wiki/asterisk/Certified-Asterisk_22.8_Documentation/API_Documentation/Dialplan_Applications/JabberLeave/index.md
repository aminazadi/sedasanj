---
title: JabberLeave() - [res_xmpp]¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/JabberLeave/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# JabberLeave() - [res\_xmpp]

### Synopsis

Leave a chat room

### Since

12.0.0

### Description

Allows Asterisk to leave a chat room.

### Syntax

```
JabberLeave(Jabber,RoomJID,[Nickname])
```

##### Arguments

- `Jabber` - Client or transport Asterisk uses to connect to Jabber.
- `RoomJID` - XMPP/Jabber JID (Name) of chat room.
- `Nickname` - The nickname Asterisk uses in the chat room.

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
