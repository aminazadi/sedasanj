---
title: CURL()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/CURL/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CURL()

### Synopsis

Retrieve content from a remote web or ftp server

### Since

10.0.0

### Description

When this function is read, a 'HTTP GET' (by default) will be used to retrieve the contents of the provided *url*. The contents are returned as the result of the function.

Example: Displaying contents of a page

```
exten => s,1,Verbose(0, ${CURL(http://localhost:8088/static/astman.css)})
```

When this function is written to, a 'HTTP GET' will be used to retrieve the contents of the provided *url*. The value written to the function specifies the destination file of the cURL'd resource.  

Example: Retrieving a file

```
exten => s,1,Set(CURL(http://localhost:8088/static/astman.css)=/var/spool/asterisk/tmp/astman.css))
```

Note

If 'live\_dangerously' in 'asterisk.conf' is set to 'no', this function can only be written to from the dialplan, and not directly from external protocols. Read operations are unaffected.

### Syntax

```
CURL(url,post-data)
```

##### Arguments

- `url` - The full URL for the resource to retrieve.
- `post-data` - Read Only  
   If specified, an 'HTTP POST' will be performed with the content of *post-data*, instead of an 'HTTP GET' (default).

### See Also

- [Dialplan Functions CURLOPT](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/CURLOPT)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
