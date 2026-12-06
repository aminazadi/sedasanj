---
title: AuthList¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Events/AuthList/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AuthList

### Synopsis

Provide details about an Address of Record (Auth) section.

### Syntax

```
Event: AuthList
ObjectType: <value>
ObjectName: <value>
Username: <value>
Md5Cred: <value>
Realm: <value>
AuthType: <value>
Password: <value>
NonceLifetime: <value>
```

##### Arguments

- `ObjectType` - The object's type. This will always be 'auth'.
- `ObjectName` - The name of this object.
- `Username` - Username to use for account
- `Md5Cred` - MD5 Hash used for authentication.
- `Realm` - SIP realm for endpoint
- `AuthType` - Authentication type
- `Password` - Plain text password used for authentication.
- `NonceLifetime` - Lifetime of a nonce associated with this authentication config.

### Class

COMMAND

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
