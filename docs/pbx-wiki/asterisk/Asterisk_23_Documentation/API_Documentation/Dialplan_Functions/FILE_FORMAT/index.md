---
title: FILE_FORMAT() - [func_env]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/FILE_FORMAT/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# FILE\_FORMAT() - [func\_env]

### Synopsis

Return the newline format of a text file.

### Since

1.8.0

### Description

Return the line terminator type:

'u' - Unix "\n" format

'd' - DOS "\r\n" format

'm' - Macintosh "\r" format

'x' - Cannot be determined

Note

If 'live\_dangerously' in 'asterisk.conf' is set to 'no', this function can only be executed from the dialplan, and not directly from external protocols.

### Syntax

```
FILE_FORMAT(filename)
```

##### Arguments

- `filename`

### See Also

- [Dialplan Functions FILE](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/FILE)
- [Dialplan Functions FILE\_COUNT\_LINE](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/FILE_COUNT_LINE)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
