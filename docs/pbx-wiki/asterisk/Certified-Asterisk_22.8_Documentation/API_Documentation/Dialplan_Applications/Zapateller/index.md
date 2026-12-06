---
title: Zapateller()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Zapateller/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Zapateller()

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
