---
title: GROUP_MATCH_COUNT()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/GROUP_MATCH_COUNT/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# GROUP\_MATCH\_COUNT()

### Synopsis

Counts the number of channels in the groups matching the specified pattern.

### Since

1.2.0

### Description

Calculates the group count for all groups that match the specified pattern. Note: category matching is applied after matching based on group. Uses standard regular expression matching on both (see regex(7)).

### Syntax

```
GROUP_MATCH_COUNT(groupmatch@category)
```

##### Arguments

- `groupmatch` - A standard regular expression used to match a group name.
- `category` - A standard regular expression used to match a category name.

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
