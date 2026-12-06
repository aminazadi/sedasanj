---
title: TestClient() - [app_test]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/TestClient/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# TestClient() - [app\_test]

### Synopsis

Execute Interface Test Client.

### Since

1.0.0

### Description

Executes test client with given *testid*. Results stored in */var/log/asterisk/testreports/-client.txt*

### Syntax

```
TestClient(testid)
```

##### Arguments

- `testid` - An ID to identify this test.

### See Also

- [Dialplan Applications TestServer](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/TestServer)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
