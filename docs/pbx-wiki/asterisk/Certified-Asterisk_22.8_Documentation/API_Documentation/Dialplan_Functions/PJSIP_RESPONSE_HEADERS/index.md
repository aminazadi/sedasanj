---
title: PJSIP_RESPONSE_HEADERS()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/PJSIP_RESPONSE_HEADERS/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIP\_RESPONSE\_HEADERS()

### Synopsis

Gets the list of SIP header names from the 200 response of INVITE message.

### Since

16.28.0, 18.14.0, 19.6.0

### Description

Returns a comma-separated list of header names (without values) from the 200 response of INVITE message. Multiple headers with the same name are included in the list only once.

For example, '${PJSIP\_RESPONSE\_HEADERS(Co)}' might return 'Contact,Content-Length,Content-Type'. As a practical example, you may use '${PJSIP\_RESPONSE\_HEADERS(X-)}' to enumerate optional extended headers.

### Syntax

```
PJSIP_RESPONSE_HEADERS(prefix)
```

##### Arguments

- `prefix` - If specified, only the headers matching the given prefix are returned.

### See Also

- [Dialplan Functions PJSIP\_RESPONSE\_HEADER](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/PJSIP_RESPONSE_HEADER)
- [Dialplan Functions PJSIP\_HEADERS](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/PJSIP_HEADERS)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
