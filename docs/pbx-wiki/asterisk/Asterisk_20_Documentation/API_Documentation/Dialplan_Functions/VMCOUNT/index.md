---
title: VMCOUNT() - [func_vmcount]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/VMCOUNT/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# VMCOUNT() - [func\_vmcount]

### Synopsis

Count the voicemails in a specified mailbox or mailboxes.

### Since

1.2.0

### Description

Count the number of voicemails in a specified mailbox, you could also specify the mailbox *folder*.

Example: Mailbox folder count

```
exten => s,1,Set(foo=${VMCOUNT(125@default)})
```

An ampersand-separated list of mailboxes may be specified to count voicemails in multiple mailboxes. If a folder is specified, this will apply to all mailboxes specified.  

Example: Multiple mailbox inbox count

```
same => n,NoOp(${VMCOUNT(1234@default&1235@default&1236@default,INBOX)})
```

### Syntax

```
VMCOUNT(vmbox[,folder])
```

##### Arguments

- `vmbox` - A mailbox or list of mailboxes
- `folder` - If not specified, defaults to 'INBOX'

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
