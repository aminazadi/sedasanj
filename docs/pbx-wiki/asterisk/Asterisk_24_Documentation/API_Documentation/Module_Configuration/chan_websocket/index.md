---
title: 'chan_websocket: Configuration for chan_websocket¶'
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Module_Configuration/chan_websocket/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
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
| [write\_timeout](#write_timeout) | Integer | 100 | false | Write timeout (ms). | 20.22.0, 22.12.0, 23.6.0, 24.0.0 |

#### Configuration Option Descriptions

##### control\_message\_format

Since: 20.18.0, 22.8.0, 23.2.0

- `plain-text` - The legacy plain text single-line message format.
- `json` - The new JSON format.

##### write\_timeout

Since: 20.22.0, 22.12.0, 23.6.0, 24.0.0

The maximum number of milliseconds to wait for a write to the WebSocket to succeed. The WebSocket will be closed and the channel hung up when the timeout is reached. For outgoing WebSocket connections, this sets the default timeout which can be overridden in websocket\_client.conf.

Note

Success means the write request was accepted by the operating system and does not imply the payload was actually transmitted or received by the server.

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
