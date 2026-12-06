---
title: 'res_pjsip_phoneprov_provider: Module that integrates res_pjsip with res_phoneprov.¶'
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Module_Configuration/res_pjsip_phoneprov_provider/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# res\_pjsip\_phoneprov\_provider: Module that integrates res\_pjsip with res\_phoneprov.

This configuration documentation is for functionality provided by res\_pjsip\_phoneprov\_provider.

## Overview

*PJSIP Phoneprov Provider*

This module creates the integration between 'res\_pjsip' and 'res\_phoneprov'.

Each user to be integrated requires a 'phoneprov' section defined in *pjsip.conf*. Each section identifies the endpoint associated with the user and any other name/value pairs to be passed on to res\_phoneprov's template substitution. Only 'MAC' and 'PROFILE' variables are required. Any other variables supplied will be passed through.

Example:

[1000]

type = phoneprovr

endpoint = ep1000

MAC = deadbeef4dad

PROFILE = grandstream2

LINEKEYS = 2

LINE = 1

OTHERVAR = othervalue

The following variables are automatically defined if an endpoint is defined for the user:

- `USERNAME` - Source: The user\_name defined in the first auth reference in the endpoint.
- `SECRET` - Source: The user\_pass defined in the first auth reference in the endpoint.
- `CALLERID` - Source: The number part of the callerid defined in the endpoint.
- `DISPLAY_NAME` - Source: The name part of the callerid defined in the endpoint.
- `LABEL` - Source: The id of the phoneprov section.

In addition to the standard variables, the following are also automatically defined:

- `ENDPOINT_ID` - Source: The id of the endpoint.
- `TRANSPORT_ID` - Source: The id of the transport used by the endpoint.
- `AUTH_ID` - Source: The id of the auth used by the endpoint.

All other template substitution variables must be explicitly defined in the phoneprov\_default or phoneprov sections.

## Configuration File: pjsip.conf

### [phoneprov]: Provides variables for each user.

### Since

12.7.0

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| \* |  |  |  | Other name/value pairs to be passed through for use in templates. |  |
| MAC |  |  |  | The mac address for this user. (required) |  |
| PROFILE |  |  |  | The phoneprov profile to use for this user. (required) |  |
| endpoint |  |  |  | The endpoint from which variables will be retrieved. |  |
| type |  |  |  | Must be of type 'phoneprov'. | 13.2.0 |

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
