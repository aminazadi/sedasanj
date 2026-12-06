---
title: GROUP_COUNT()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/GROUP_COUNT/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
