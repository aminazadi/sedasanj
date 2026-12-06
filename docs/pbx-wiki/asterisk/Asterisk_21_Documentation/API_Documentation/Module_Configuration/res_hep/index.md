---
title: 'res_hep: Resource for integration with Homer using HEPv3¶'
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/Module_Configuration/res_hep/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# res\_hep: Resource for integration with Homer using HEPv3

This configuration documentation is for functionality provided by res\_hep.

## Configuration File: hep.conf

### [general]: General settings.

### Since

12.2.0

The *general* settings section contains information to configure Asterisk as a Homer capture agent.

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| capture\_address |  |  |  | The address and port of the Homer server to send packets to. | 13.16.0, 14.5.0 |
| capture\_id |  | 0 |  | The ID for this capture agent. | 12.2.0 |
| capture\_name |  |  |  | The name for this capture agent. | 18.16.0, 20.1.0 |
| capture\_password |  |  |  | If set, the authentication password to send to Homer. | 12.2.0 |
| [enabled](#enabled) |  | yes |  | Enable or disable packet capturing. | 12.2.0 |
| [uuid\_type](#uuid_type) |  | call-id |  | The preferred type of UUID to pass to Homer. | 12.2.0 |

#### Configuration Option Descriptions

##### enabled

Since: 12.2.0

- `no`
- `yes`

##### uuid\_type

Since: 12.2.0

- `call-id` - Use the PJSIP Call-Id
- `channel` - Use the Asterisk channel name

### Generated Version

This documentation was generated from Asterisk branch 21 using version GIT
