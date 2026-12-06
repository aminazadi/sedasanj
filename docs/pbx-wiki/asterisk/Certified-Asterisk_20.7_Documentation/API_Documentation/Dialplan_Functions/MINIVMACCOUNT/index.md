---
title: MINIVMACCOUNT()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/MINIVMACCOUNT/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MINIVMACCOUNT()

### Synopsis

Gets MiniVoicemail account information.

### Description

### Syntax

```
MINIVMACCOUNT(account:item)
```

##### Arguments

- `account`
- `item` - Valid items are:

  - `path` - Path to account mailbox (if account exists, otherwise temporary mailbox).
  - `hasaccount` - 1 is static Minivm account exists, 0 otherwise.
  - `fullname` - Full name of account owner.
  - `email` - Email address used for account.
  - `etemplate` - Email template for account (default template if none is configured).
  - `ptemplate` - Pager template for account (default template if none is configured).
  - `accountcode` - Account code for the voicemail account.
  - `pincode` - Pin code for voicemail account.
  - `timezone` - Time zone for voicemail account.
  - `language` - Language for voicemail account.
  - `<channel variable name>` - Channel variable value (set in configuration for account).

### See Also

- [Dialplan Applications MinivmRecord](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/MinivmRecord)
- [Dialplan Applications MinivmGreet](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/MinivmGreet)
- [Dialplan Applications MinivmNotify](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/MinivmNotify)
- [Dialplan Applications MinivmDelete](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/MinivmDelete)
- [Dialplan Applications MinivmAccMess](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/MinivmAccMess)
- [Dialplan Applications MinivmMWI](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/MinivmMWI)
- [Dialplan Functions MINIVMCOUNTER](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/MINIVMCOUNTER)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
