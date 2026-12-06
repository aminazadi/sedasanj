---
title: 'res_aeap: Asterisk External Application Protocol (AEAP) module for Asterisk¶'
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Module_Configuration/res_aeap/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# res\_aeap: Asterisk External Application Protocol (AEAP) module for Asterisk

This configuration documentation is for functionality provided by res\_aeap.

## Configuration File: aeap.conf

### [client]: AEAP client options

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| [codecs](#codecs) | Codec |  | false | Optional media codec(s) |  |
| protocol | String |  | false | The application protocol. |  |
| type | None |  | false | Must be of type 'client'. |  |
| url | String |  | false | The URL of the server to connect to. |  |

#### Configuration Option Descriptions

##### codecs

If this is specified, Asterisk will use this for codec related negotiations with the external application. Otherwise, Asterisk will default to using the codecs configured on the endpoint.

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
