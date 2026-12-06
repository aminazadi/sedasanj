---
title: MASTER_CHANNEL() - [func_channel]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/MASTER_CHANNEL/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MASTER\_CHANNEL() - [func\_channel]

### Synopsis

Gets or sets variables on the master channel

### Since

1.8.0

### Description

Allows access to the oldest channel associated with the current channel if it still exists. If the channel is the master channel or the master channel no longer exists then access local channel variables instead. In other words, the master channel is the channel identified by the channel's linkedid.

### Syntax

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
