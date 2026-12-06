---
title: ResourceListDetail - [res_pjsip_pubsub]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Events/ResourceListDetail/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ResourceListDetail - [res\_pjsip\_pubsub]

### Synopsis

Provides details about a resource list.

### Since

13.0.0

### Syntax

```
Event: ResourceListDetail
ObjectType: <value>
ObjectName: <value>
Event: <value>
FullState: <value>
ListItem: <value>
NotificationBatchInterval: <value>
ResourceDisplayName: <value>
```

##### Arguments

- `ObjectType` - The object's type. This will always be 'resource\_list'.
- `ObjectName` - The name of this object.
- `Event` - The SIP event package that the list resource belong to.
- `FullState` - Indicates if the entire list's state should be sent out.
- `ListItem` - A comma-separated list of resources that belong to this resource list.
- `NotificationBatchInterval` - Time Asterisk should wait, in milliseconds, before sending notifications.
- `ResourceDisplayName` - Indicates whether display name of resource or the resource name being reported.

### Class

COMMAND

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
