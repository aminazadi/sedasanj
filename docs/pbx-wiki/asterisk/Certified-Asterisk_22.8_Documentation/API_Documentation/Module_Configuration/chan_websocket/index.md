---
title: 'chan_websocket: Configuration for chan_websocket¶'
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Module_Configuration/chan_websocket/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# chan\_websocket: Configuration for chan\_websocket

This configuration documentation is for functionality provided by chan\_websocket.

## Overview

*WebSocket Channel Driver*

## Configuration File: chan\_websocket.conf

### [global]: Global settings for chan\_websocket

### Since

20.18.0, 22.8.0, 23.2.0

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| [control\_message\_format](#control_message_format) | Custom | plain-text | false | Determines the format used for sending and receiving control mesages on the websocket. | 20.18.0, 22.8.0, 23.2.0 |

#### Configuration Option Descriptions

##### control\_message\_format

Since: 20.18.0, 22.8.0, 23.2.0

- `plain-text` - The legacy plain text single-line message format.
- `json` - The new JSON format.

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
