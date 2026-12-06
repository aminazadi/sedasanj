---
title: Lua Dialplan Hints
source: https://docs.asterisk.org/Configuration/Dialplan/Lua-Dialplan-Configuration/Lua-Dialplan-Hints/
system: asterisk
component: Configuration
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Lua Dialplan Hints

In Asterisk 10 dialplan hints can be specified in `extensions.lua` in a manner similar to the way extensions are specified.

extensions.lua

```
hints = {
    default = {
        ["100"] = "SIP/100"
    },
    office = {
        ["500"] = "SIP/500"
    },
    home = {
        ["200"] = "SIP/200",
        ["201"] = "SIP/201"
    }
}
```
