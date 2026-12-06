---
title: VMAuthenticate() - [app_voicemail_imap]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/VMAuthenticate/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# VMAuthenticate() - [app\_voicemail\_imap]

### Synopsis

Authenticate with Voicemail passwords.

### Since

1.2.0

### Description

This application behaves the same way as the Authenticate application, but the passwords are taken from *voicemail.conf*. If the *mailbox* is specified, only that mailbox's password will be considered valid. If the *mailbox* is not specified, the channel variable **AUTH\_MAILBOX** will be set with the authenticated mailbox.

The VMAuthenticate application will exit if the following DTMF digit is entered as Mailbox or Password, and the extension exists:

- `*` - Jump to the 'a' extension in the current dialplan context.

### Syntax

```
VMAuthenticate([mailbox@[context]],[options])
```

##### Arguments

- `mailbox`

  - `mailbox`
  - `context`
- `options`

  - `s` - Skip playing the initial prompts.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
