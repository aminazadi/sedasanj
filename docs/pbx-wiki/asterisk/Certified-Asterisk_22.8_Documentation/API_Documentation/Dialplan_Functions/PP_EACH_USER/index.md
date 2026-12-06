---
title: PP_EACH_USER()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/PP_EACH_USER/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PP\_EACH\_USER()

### Synopsis

Generate a string for each phoneprov user.

### Since

1.6.0

### Description

Pass in a string, with phoneprov variables you want substituted in the format of %{VARNAME}, and you will get the string rendered for each user in phoneprov excluding ones with MAC address *exclude\_mac*. Probably not useful outside of res\_phoneprov.

Example: ${PP\_EACH\_USER(%{DISPLAY\_NAME}|${MAC})

### Syntax

```
PP_EACH_USER(string,exclude_mac)
```

##### Arguments

- `string`
- `exclude_mac`

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
