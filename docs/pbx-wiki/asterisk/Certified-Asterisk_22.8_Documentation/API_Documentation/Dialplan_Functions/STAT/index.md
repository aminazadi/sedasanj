---
title: STAT()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/STAT/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# STAT()

### Synopsis

Does a check on the specified file.

### Since

1.4.0

### Description

Note

If 'live\_dangerously' in 'asterisk.conf' is set to 'no', this function can only be executed from the dialplan, and not directly from external protocols.

### Syntax

```
STAT(flag,filename)
```

##### Arguments

- `flag` - Flag may be one of the following:  
   d - Checks if the file is a directory.  
   e - Checks if the file exists.  
   f - Checks if the file is a regular file.  
   m - Returns the file mode (in octal)  
   s - Returns the size (in bytes) of the file  
   A - Returns the epoch at which the file was last accessed.  
   C - Returns the epoch at which the inode was last changed.  
   M - Returns the epoch at which the file was last modified.
- `filename`

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
