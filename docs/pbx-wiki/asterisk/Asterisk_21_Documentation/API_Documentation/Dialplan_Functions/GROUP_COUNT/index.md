---
title: GROUP_COUNT()¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/Dialplan_Functions/GROUP_COUNT/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# GROUP\_COUNT()

### Synopsis

Counts the number of channels in the specified group.

### Since

1.2.0

### Description

Calculates the group count for the specified group, or uses the channel's current group if not specified (and non-empty).

### Syntax

```
GROUP_COUNT(groupname@category)
```

##### Arguments

- `groupname` - Group name.
- `category` - Category name

### Generated Version

This documentation was generated from Asterisk branch 21 using version GIT
