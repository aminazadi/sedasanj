---
title: FILE_FORMAT()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/FILE_FORMAT/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# FILE\_FORMAT()

### Synopsis

Return the newline format of a text file.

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

- [Dialplan Functions FILE](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/FILE)
- [Dialplan Functions FILE\_COUNT\_LINE](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/FILE_COUNT_LINE)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
