---
title: 'res_pjsip_outbound_publish: SIP resource for outbound publish¶'
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Module_Configuration/res_pjsip_outbound_publish/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# res\_pjsip\_outbound\_publish: SIP resource for outbound publish

This configuration documentation is for functionality provided by res\_pjsip\_outbound\_publish.

## Overview

*Outbound Publish*

This module allows 'res\_pjsip' to publish to other SIP servers.

## Configuration File: pjsip.conf

### [outbound-publish]: The configuration for outbound publish

### Since

13.0.0

Publish is *COMPLETELY* separate from the rest of 'pjsip.conf'. A minimal configuration consists of setting a 'server\_uri' and 'event'.

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| event | String |  | false | Event type of the PUBLISH. | 13.0.0 |
| expiration | Unsigned Integer | 3600 | false | Expiration time for publications in seconds | 13.0.0 |
| [from\_uri](#from_uri) | String |  | false | SIP URI to use in the From header | 13.0.0 |
| max\_auth\_attempts | Unsigned Integer | 5 | false | Maximum number of authentication attempts before stopping the publication. | 13.0.0 |
| [multi\_user](#multi_user) | Boolean | no | false | Enable multi-user support | 14.0.0 |
| [outbound\_auth](#outbound_auth) | Custom |  | false | Authentication object(s) to be used for outbound publishes. | 13.0.0 |
| [outbound\_proxy](#outbound_proxy) | String |  | false | Full SIP URI of the outbound proxy used to send publishes | 13.0.0 |
| [server\_uri](#server_uri) | String |  | false | SIP URI of the server and entity to publish to | 13.0.0 |
| [to\_uri](#to_uri) | String |  | false | SIP URI to use in the To header | 13.0.0 |
| [transport](#transport) | String |  | false | Transport used for outbound publish | 13.9.0 |
| type | None |  | false | Must be of type 'outbound-publish'. | 13.0.0 |

#### Configuration Option Descriptions

##### from\_uri

Since: 13.0.0

This is the URI that will be placed into the From header of outgoing PUBLISH messages. If no URI is specified then the URI provided in 'server\_uri' will be used.

##### multi\_user

Since: 14.0.0

When enabled the user portion of the server uri is replaced by a dynamically created user

##### outbound\_auth

Since: 13.0.0

This is a comma-delimited list of *auth* sections defined in *pjsip.conf* used to respond to outbound authentication challenges.

Note

Using the same auth section for inbound and outbound authentication is not recommended. There is a difference in meaning for an empty realm setting between inbound and outbound authentication uses. See the auth realm description for details.

##### outbound\_proxy

Since: 13.0.0

Proxy through which to send requests, a full SIP URI must be provided (default: ""). Consider adding \;lr for loose routing (to keep user@domain in the request URI).

##### server\_uri

Since: 13.0.0

This is the URI at which to find the entity and server to send the outbound PUBLISH to. This URI is used as the request URI of the outbound PUBLISH request from Asterisk.

##### to\_uri

Since: 13.0.0

This is the URI that will be placed into the To header of outgoing PUBLISH messages. If no URI is specified then the URI provided in 'server\_uri' will be used.

##### transport

Since: 13.9.0

Note

A *transport* configured in 'pjsip.conf'. As with other 'res\_pjsip' modules, this will use the first available transport of the appropriate type if unconfigured.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
