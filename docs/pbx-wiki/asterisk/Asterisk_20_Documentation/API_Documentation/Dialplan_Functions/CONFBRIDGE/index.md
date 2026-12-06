---
title: CONFBRIDGE() - [app_confbridge]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/CONFBRIDGE/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CONFBRIDGE() - [app\_confbridge]

### Synopsis

Set a custom dynamic bridge, user, or menu profile on a channel for the ConfBridge application using the same options available in confbridge.conf.

### Since

10.0.0

### Description

A custom profile uses the default profile type settings defined in *confbridge.conf* as defaults if the profile template is not explicitly specified first.

For 'bridge' profiles the default template is 'default\_bridge'.

For 'menu' profiles the default template is 'default\_menu'.

For 'user' profiles the default template is 'default\_user'.

---- Example 1 ----

In this example the custom user profile set on the channel will automatically be used by the ConfBridge application.

Example: Example 1

```
exten => 1,1,Answer()
```

; In this example the effect of the following line is  

; implied:

Example: Example 1b

```
same => n,Set(CONFBRIDGE(user,template)=default_user)
same => n,Set(CONFBRIDGE(user,announce_join_leave)=yes)
same => n,Set(CONFBRIDGE(user,startmuted)=yes)
same => n,ConfBridge(1)
```

---- Example 2 ----  

This example shows how to use a predefined user profile in *confbridge.conf* as a template for a dynamic profile. Here we make an admin/marked user out of the 'my\_user' profile that you define in *confbridge.conf*.

Example: Example 2

```
exten => 1,1,Answer()
same => n,Set(CONFBRIDGE(user,template)=my_user)
same => n,Set(CONFBRIDGE(user,admin)=yes)
same => n,Set(CONFBRIDGE(user,marked)=yes)
same => n,ConfBridge(1)
```

### Syntax

```
CONFBRIDGE(type,option)
```

##### Arguments

- `type` - To what type of conference profile the option applies.

  - `bridge`
  - `menu`
  - `user`
- `option` - Option refers to a *confbridge.conf* option that is being set dynamically on this channel, or 'clear' to remove already applied profile options from the channel.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
