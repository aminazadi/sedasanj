---
title: 'res_hep: Resource for integration with Homer using HEPv3¶'
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Module_Configuration/res_hep/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# res\_hep: Resource for integration with Homer using HEPv3

This configuration documentation is for functionality provided by res\_hep.

## Configuration File: hep.conf

### [general]: General settings.

The *general* settings section contains information to configure Asterisk as a Homer capture agent.

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| capture\_address |  |  |  | The address and port of the Homer server to send packets to. |  |
| capture\_id |  | 0 |  | The ID for this capture agent. |  |
| capture\_name |  |  |  | The name for this capture agent. |  |
| capture\_password |  |  |  | If set, the authentication password to send to Homer. |  |
| [enabled](#enabled) |  | yes |  | Enable or disable packet capturing. |  |
| [uuid\_type](#uuid_type) |  | call-id |  | The preferred type of UUID to pass to Homer. |  |

#### Configuration Option Descriptions

##### enabled

- `no`
- `yes`

##### uuid\_type

- `call-id` - Use the PJSIP Call-Id
- `channel` - Use the Asterisk channel name

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
