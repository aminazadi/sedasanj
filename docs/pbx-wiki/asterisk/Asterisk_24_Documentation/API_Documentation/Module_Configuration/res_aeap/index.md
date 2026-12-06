---
title: 'res_aeap: Asterisk External Application Protocol (AEAP) module for Asterisk¶'
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Module_Configuration/res_aeap/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# res\_aeap: Asterisk External Application Protocol (AEAP) module for Asterisk

This configuration documentation is for functionality provided by res\_aeap.

## Configuration File: aeap.conf

### [client]: AEAP client options

### Since

18.12.0, 19.4.0

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| [codecs](#codecs) | Codec |  | false | Optional media codec(s) | 18.12.0, 19.4.0 |
| protocol | String |  | false | The application protocol. | 18.12.0, 19.4.0 |
| type | None |  | false | Must be of type 'client'. | 18.12.0, 19.4.0 |
| url | String |  | false | The URL of the server to connect to. | 18.12.0, 19.4.0 |

#### Configuration Option Descriptions

##### codecs

Since: 18.12.0, 19.4.0

If this is specified, Asterisk will use this for codec related negotiations with the external application. Otherwise, Asterisk will default to using the codecs configured on the endpoint.

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
