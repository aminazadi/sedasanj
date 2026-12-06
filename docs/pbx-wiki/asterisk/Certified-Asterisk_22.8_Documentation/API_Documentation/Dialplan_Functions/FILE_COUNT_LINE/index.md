---
title: FILE_COUNT_LINE()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/FILE_COUNT_LINE/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# FILE\_COUNT\_LINE()

### Synopsis

Obtains the number of lines of a text file.

### Since

1.8.0

### Description

Returns the number of lines, or '-1' on error.

Note

If 'live\_dangerously' in 'asterisk.conf' is set to 'no', this function can only be executed from the dialplan, and not directly from external protocols.

### Syntax

```
FILE_COUNT_LINE(filename,format)
```

##### Arguments

- `filename`
- `format` - Format may be one of the following:

  - `u` - Unix newline format.
  - `d` - DOS newline format.
  - `m` - Macintosh newline format.

  Note

  If not specified, an attempt will be made to determine the newline format type.

### See Also

- [Dialplan Functions FILE](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/FILE)
- [Dialplan Functions FILE\_FORMAT](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/FILE_FORMAT)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
