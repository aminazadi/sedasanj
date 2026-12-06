---
title: PJSIPShowContacts - [res_pjsip]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/AMI_Actions/PJSIPShowContacts/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIPShowContacts - [res\_pjsip]

### Synopsis

Lists PJSIP Contacts.

### Since

16.0.0

### Description

Provides a listing of all Contacts. For each Contact a 'ContactList' event is raised that contains relevant attributes and status information. Once all contacts have been listed a 'ContactListComplete' event is issued.

### Syntax

```
Action: PJSIPShowContacts
```

##### Arguments

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
