---
title: LOG_GROUP()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/LOG_GROUP/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# LOG\_GROUP()

### Synopsis

Set the channel group name for log filtering on this channel

### Since

18.21.0, 20.6.0, 21.1.0

### Description

Assign a channel to a group for log filtering.

Because this application can result in dialplan execution logs being suppressed (or unsuppressed) from the CLI if filtering is active, it is recommended to call this as soon as possible when dialplan execution begins.

Calling this multiple times will replace any previous group assignment.

Example: Associate channel with group test

```
exten => s,1,Set(LOG_GROUP()=test)
same => n,NoOp() ; if a logging call ID group filter name is enabled but test is not included, you will not see this
```

Example: Associate channel with group important

```
exten => s,1,Set(LOG_GROUP()=important)
same => n,Set(foo=bar) ; do some important things to show on the CLI (assuming it is filtered with important enabled)
same => n,Set(LOG_GROUP()=) ; remove from group important to stop showing execution on the CLI
same => n,Wait(5) ; do some unimportant stuff
```

### Syntax

```
LOG_GROUP([group])
```

##### Arguments

- `group` - Channel log group name. Leave empty to remove any existing group membership.  
   You can use any arbitrary alphanumeric name that can then be used by the "logger filter changroup" CLI command to filter dialplan output by group name.

### See Also

- [Dialplan Applications Log](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Log)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
