---
title: SET PRIORITY¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/set_priority/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SET PRIORITY

### Synopsis

Set channel dialplan priority.

### Since

0.4.0

### Description

Changes the priority for continuation upon exiting the application. The priority must be a valid priority or label.

### Syntax

```
SET PRIORITY PRIORITY
```

##### Arguments

- `priority`

### See Also

- [AGI Commands set\_context](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/set_context)
- [AGI Commands set\_extension](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/set_extension)
- [Dialplan Applications AGI](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
