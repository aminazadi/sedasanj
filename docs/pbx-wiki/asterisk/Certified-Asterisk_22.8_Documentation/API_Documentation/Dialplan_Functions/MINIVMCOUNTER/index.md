---
title: MINIVMCOUNTER()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/MINIVMCOUNTER/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MINIVMCOUNTER()

### Synopsis

Reads or sets counters for MiniVoicemail message.

### Since

1.6.0

### Description

The operation is atomic and the counter is locked while changing the value. The counters are stored as text files in the minivm account directories. It might be better to use realtime functions if you are using a database to operate your Asterisk.

### Syntax

```
MINIVMCOUNTER(account:name:operand)
```

##### Arguments

- `account` - If account is given and it exists, the counter is specific for the account.  
   If account is a domain and the domain directory exists, counters are specific for a domain.
- `name` - The name of the counter is a string, up to 10 characters.
- `operand` - The counters never goes below zero. Valid operands for changing the value of a counter when assigning a value are:

  - `i` - Increment by value.
  - `d` - Decrement by value.
  - `s` - Set to value.

### See Also

- [Dialplan Applications MinivmRecord](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/MinivmRecord)
- [Dialplan Applications MinivmGreet](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/MinivmGreet)
- [Dialplan Applications MinivmNotify](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/MinivmNotify)
- [Dialplan Applications MinivmDelete](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/MinivmDelete)
- [Dialplan Applications MinivmAccMess](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/MinivmAccMess)
- [Dialplan Applications MinivmMWI](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/MinivmMWI)
- [Dialplan Functions MINIVMACCOUNT](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/MINIVMACCOUNT)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
