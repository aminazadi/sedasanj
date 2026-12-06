---
title: TestClient()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/TestClient/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# TestClient()

### Synopsis

Execute Interface Test Client.

### Description

Executes test client with given *testid*. Results stored in */var/log/asterisk/testreports/-client.txt*

### Syntax

```
TestClient(testid)
```

##### Arguments

- `testid` - An ID to identify this test.

### See Also

- [Dialplan Applications TestServer](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/TestServer)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
