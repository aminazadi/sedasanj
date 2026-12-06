---
title: JabberSend - [res_xmpp]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/JabberSend/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# JabberSend - [res\_xmpp]

### Synopsis

Sends a message to a Jabber Client.

### Since

1.4.0

### Description

Sends a message to a Jabber Client.

### Syntax

```
Action: JabberSend
ActionID: <value>
Jabber: <value>
JID: <value>
Message: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Jabber` - Client or transport Asterisk uses to connect to JABBER.
- `JID` - XMPP/Jabber JID (Name) of recipient.
- `Message` - Message to be sent to the buddy.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
