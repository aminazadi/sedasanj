---
title: PrivacyManager()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/PrivacyManager/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PrivacyManager()

### Synopsis

Require phone number to be entered, if no CallerID sent

### Since

0.4.0

### Description

If no Caller*ID is sent, PrivacyManager answers the channel and asks the caller to enter their phone number. The caller is given *maxretries* attempts to do so. The application does \*nothing* if Caller\*ID was received on the channel.

The application sets the following channel variable upon completion:

- `PRIVACYMGRSTATUS` - The status of the privacy manager's attempt to collect a phone number from the user.

  - `SUCCESS`
  - `FAILED`

### Syntax

```
PrivacyManager([maxretries,[minlength,[options,[context]]]])
```

##### Arguments

- `maxretries` - Total tries caller is allowed to input a callerid. Defaults to '3'.
- `minlength` - Minimum allowable digits in the input callerid number. Defaults to '10'.
- `options` - Position reserved for options.
- `context` - Context to check the given callerid against patterns.

### See Also

- [Dialplan Applications Zapateller](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Zapateller)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
