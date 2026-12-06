---
title: JACK()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/JACK/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# JACK()

### Synopsis

Jack Audio Connection Kit

### Since

1.6.0

### Description

When executing this application, two jack ports will be created; one input and one output. Other applications can be hooked up to these ports to access audio coming from, or being send to the channel.

### Syntax

```
JACK([options])
```

##### Arguments

- `options`

  - `s(name)`

    - `name` **required** - Connect to the specified jack server name
  - `i(name)`

    - `name` **required** - Connect the output port that gets created to the specified jack input port
  - `o(name)`

    - `name` **required** - Connect the input port that gets created to the specified jack output port
  - `c(name)`

    - `name` **required** - By default, Asterisk will use the channel name for the jack client name.  
       Use this option to specify a custom client name.

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
