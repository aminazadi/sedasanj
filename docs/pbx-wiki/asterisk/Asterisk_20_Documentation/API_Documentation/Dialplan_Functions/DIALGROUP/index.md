---
title: DIALGROUP() - [func_dialgroup]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/DIALGROUP/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DIALGROUP() - [func\_dialgroup]

### Synopsis

Manages a group of users for dialing.

### Since

1.6.0

### Description

Presents an interface meant to be used in concert with the Dial application, by presenting a list of channels which should be dialled when referenced.

When DIALGROUP is read from, the argument is interpreted as the particular *group* for which a dial should be attempted. When DIALGROUP is written to with no arguments, the entire list is replaced with the argument specified.

Functionality is similar to a queue, except that when no interfaces are available, execution may continue in the dialplan. This is useful when you want certain people to be the first to answer any calls, with immediate fallback to a queue when the front line people are busy or unavailable, but you still want front line people to log in and out of that group, just like a queue.

Example: Add 2 endpoints to a dial group

```
exten => 1,1,Set(DIALGROUP(mygroup,add)=SIP/10)
same => n,Set(DIALGROUP(mygroup,add)=SIP/20)
same => n,Dial(${DIALGROUP(mygroup)})
```

### Syntax

```
DIALGROUP(group,op)
```

##### Arguments

- `group`
- `op` - The operation name, possible values are:  
   add - add a channel name or interface (write-only)  
   del - remove a channel name or interface (write-only)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
