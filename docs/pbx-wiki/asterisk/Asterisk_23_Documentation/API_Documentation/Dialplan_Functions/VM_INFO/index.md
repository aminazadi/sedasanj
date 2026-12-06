---
title: VM_INFO() - [app_voicemail_imap]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/VM_INFO/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# VM\_INFO() - [app\_voicemail\_imap]

### Synopsis

Returns the selected attribute from a mailbox.

### Since

11.0.0

### Description

Returns the selected attribute from the specified *mailbox*. If *context* is not specified, defaults to the 'default' context. Where the *folder* can be specified, common folders include 'INBOX', 'Old', 'Work', 'Family' and 'Friends'.

### Syntax

```
VM_INFO(mailbox,attribute[,folder])
```

##### Arguments

- `mailbox`

  - `mailbox` **required**
  - `context`
- `attribute`

  - `count` - Count of messages in specified *folder*. If *folder* is not specified, defaults to 'INBOX'.
  - `email` - E-mail address associated with the mailbox.
  - `exists` - Returns a boolean of whether the corresponding *mailbox* exists.
  - `fullname` - Full name associated with the mailbox.
  - `language` - Mailbox language if overridden, otherwise the language of the channel.
  - `locale` - Mailbox locale if overridden, otherwise global locale.
  - `pager` - Pager e-mail address associated with the mailbox.
  - `password` - Mailbox access password.
  - `tz` - Mailbox timezone if overridden, otherwise global timezone
- `folder` - If not specified, 'INBOX' is assumed.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
