---
title: JabberSend - [res_xmpp]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Actions/JabberSend/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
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

This documentation was generated from Asterisk branch 24 using version GIT
