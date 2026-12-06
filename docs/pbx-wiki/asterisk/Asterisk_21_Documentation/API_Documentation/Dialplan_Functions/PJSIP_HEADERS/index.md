---
title: PJSIP_HEADERS()¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/Dialplan_Functions/PJSIP_HEADERS/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIP\_HEADERS()

### Synopsis

Gets the list of SIP header names from an INVITE message.

### Since

16.20.0, 18.6.0

### Description

Returns a comma-separated list of header names (without values) from the INVITE message. Multiple headers with the same name are included in the list only once.

For example, '${PJSIP\_HEADERS(Co)}' might return 'Contact,Content-Length,Content-Type'. As a practical example, you may use '${PJSIP\_HEADERS(X-)}' to enumerate optional extended headers.

### Syntax

```
PJSIP_HEADERS(prefix)
```

##### Arguments

- `prefix` - If specified, only the headers matching the given prefix are returned.

### See Also

- [Dialplan Functions PJSIP\_HEADER](/Asterisk_21_Documentation/API_Documentation/Dialplan_Functions/PJSIP_HEADER)

### Generated Version

This documentation was generated from Asterisk branch 21 using version GIT
