---
title: udptl¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Module_Configuration/udptl/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# udptl

This configuration documentation is for functionality provided by udptl.

## Configuration File: udptl.conf

### [global]: Global options for configuring UDPTL

### Since

12.0.0

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| t38faxmaxdatagram | Custom |  | false | Removed | 11.0.0 |
| t38faxudpec | Custom |  | false | Removed | 11.0.0 |
| udptlchecksums | Boolean | yes | false | Whether to enable or disable UDP checksums on UDPTL traffic | 11.0.0 |
| udptlend | Unsigned Integer | 4999 | false | The end of the UDPTL port range | 11.0.0 |
| udptlfecentries | Unsigned Integer |  | false | The number of error correction entries in a UDPTL packet | 11.0.0 |
| udptlfecspan | Unsigned Integer |  | false | The span over which parity is calculated for FEC in a UDPTL packet | 11.0.0 |
| udptlstart | Unsigned Integer | 4000 | false | The start of the UDPTL port range | 11.0.0 |
| use\_even\_ports | Boolean | no | false | Whether to only use even-numbered UDPTL ports | 11.0.0 |

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
