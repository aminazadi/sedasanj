---
title: Zapateller() - [app_zapateller]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/Zapateller/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Zapateller() - [app\_zapateller]

### Synopsis

Block telemarketers with SIT.

### Since

0.1.12

### Description

Generates special information tone to block telemarketers from calling you.

This application will set the following channel variable upon completion:

- `ZAPATELLERSTATUS` - This will contain the last action accomplished by the Zapateller application. Possible values include:

  - `NOTHING`
  - `ANSWERED`
  - `ZAPPED`

### Syntax

```
Zapateller(options)
```

##### Arguments

- `options` - Comma delimited list of options.

  - `answer` - Causes the line to be answered before playing the tone.
  - `nocallerid` - Causes Zapateller to only play the tone if there is no callerid information available.

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
