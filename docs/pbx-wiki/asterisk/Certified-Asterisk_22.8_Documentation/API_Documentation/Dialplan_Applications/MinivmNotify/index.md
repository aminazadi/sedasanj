---
title: MinivmNotify()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/MinivmNotify/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MinivmNotify()

### Synopsis

Notify voicemail owner about new messages.

### Since

1.6.1.0

### Description

This application is part of the Mini-Voicemail system, configured in minivm.conf.

MiniVMnotify forwards messages about new voicemail to e-mail and pager. If there's no user account for that address, a temporary account will be used with default options (set in *minivm.conf*).

If the channel variable **MVM\_COUNTER** is set, this will be used in the message file name and available in the template for the message.

If no template is given, the default email template will be used to send email and default pager template to send paging message (if the user account is configured with a paging address.

- `MVM_NOTIFY_STATUS` - This is the status of the notification attempt

  - `SUCCESS`
  - `FAILED`

### Syntax

```
MinivmNotify(username@domain,[options])
```

##### Arguments

- `mailbox`

  - `username` **required** - Voicemail username
  - `domain` **required** - Voicemail domain
- `options`

  - `template` - E-mail template to use for voicemail notification

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
