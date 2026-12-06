---
title: UserEvent() - [app_userevent]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/UserEvent/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# UserEvent() - [app\_userevent]

### Synopsis

Send an arbitrary user-defined event to parties interested in a channel (AMI users and relevant res\_stasis applications).

### Since

1.0.0

### Description

Sends an arbitrary event to interested parties, with an optional *body* representing additional arguments. The *body* may be specified as a ',' delimited list of key:value pairs.

For AMI, each additional argument will be placed on a new line in the event and the format of the event will be:

Event: UserEvent

UserEvent:

[body]

If no *body* is specified, only Event and UserEvent headers will be present.

For res\_stasis applications, the event will be provided as a JSON blob with additional arguments appearing as keys in the object and the *eventname* under the *eventname* key.

### Syntax

```
UserEvent(eventname,[body])
```

##### Arguments

- `eventname`
- `body`

### See Also

- [AMI Actions UserEvent](/Asterisk_22_Documentation/API_Documentation/AMI_Actions/UserEvent)
- [AMI Events UserEvent](/Asterisk_22_Documentation/API_Documentation/AMI_Events/UserEvent)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
