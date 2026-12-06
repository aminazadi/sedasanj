---
title: ImportVar()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/ImportVar/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ImportVar()

### Synopsis

Import a variable from a channel into a new variable.

### Description

This application imports a *variable* from the specified *channel* (as opposed to the current one) and stores it as a variable (*newvar*) in the current channel (the channel that is calling this application). Variables created by this application have the same inheritance properties as those created with the 'Set' application.

### Syntax

```
ImportVar(newvar=channelname,variable)
```

##### Arguments

- `newvar`
- `vardata`

  - `channelname` **required**
  - `variable` **required**

### See Also

- [Dialplan Applications Set](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/Set)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
