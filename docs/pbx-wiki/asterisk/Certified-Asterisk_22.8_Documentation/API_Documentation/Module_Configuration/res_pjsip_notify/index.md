---
title: 'res_pjsip_notify: Module that supports sending NOTIFY requests to endpoints
  from external sources¶'
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Module_Configuration/res_pjsip_notify/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# res\_pjsip\_notify: Module that supports sending NOTIFY requests to endpoints from external sources

This configuration documentation is for functionality provided by res\_pjsip\_notify.

## Configuration File: pjsip\_notify.conf

### [general]: Unused, but reserved.

### [notify]: Configuration of a NOTIFY request.

### Since

12.0.0

Each key-value pair in a 'notify' configuration section defines either a SIP header to send in the request or a line of content in the request message body. A key of 'Content' is treated as part of the message body and is appended in sequential order; any other header is treated as part of the SIP request.

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
|  | Custom |  | false | A key/value pair to add to a NOTIFY request. |  |

#### Configuration Option Descriptions

##### 

If the key is 'Content', it will be treated as part of the message body. Otherwise, it will be added as a header in the NOTIFY request.

The following headers are reserved and cannot be specified:

- `Call-ID`
- `Contact`
- `CSeq`
- `To`
- `From`
- `Record-Route`
- `Route`
- `Via`

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
