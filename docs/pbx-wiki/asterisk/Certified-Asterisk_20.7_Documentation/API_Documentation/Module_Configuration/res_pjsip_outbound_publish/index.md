---
title: 'res_pjsip_outbound_publish: SIP resource for outbound publish¶'
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Module_Configuration/res_pjsip_outbound_publish/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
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

Publish is *COMPLETELY* separate from the rest of 'pjsip.conf'. A minimal configuration consists of setting a 'server\_uri' and 'event'.

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| event | String |  | false | Event type of the PUBLISH. |  |
| expiration | Unsigned Integer | 3600 | false | Expiration time for publications in seconds |  |
| [from\_uri](#from_uri) | String |  | false | SIP URI to use in the From header |  |
| max\_auth\_attempts | Unsigned Integer | 5 | false | Maximum number of authentication attempts before stopping the publication. |  |
| [multi\_user](#multi_user) | Boolean | no | false | Enable multi-user support |  |
| [outbound\_auth](#outbound_auth) | Custom |  | false | Authentication object(s) to be used for outbound publishes. |  |
| outbound\_proxy | String |  | false | Full SIP URI of the outbound proxy used to send publishes |  |
| [server\_uri](#server_uri) | String |  | false | SIP URI of the server and entity to publish to |  |
| [to\_uri](#to_uri) | String |  | false | SIP URI to use in the To header |  |
| [transport](#transport) | String |  | false | Transport used for outbound publish |  |
| type | None |  | false | Must be of type 'outbound-publish'. |  |

#### Configuration Option Descriptions

##### from\_uri

This is the URI that will be placed into the From header of outgoing PUBLISH messages. If no URI is specified then the URI provided in 'server\_uri' will be used.

##### multi\_user

When enabled the user portion of the server uri is replaced by a dynamically created user

##### outbound\_auth

This is a comma-delimited list of *auth* sections defined in *pjsip.conf* used to respond to outbound authentication challenges.

Note

Using the same auth section for inbound and outbound authentication is not recommended. There is a difference in meaning for an empty realm setting between inbound and outbound authentication uses. See the auth realm description for details.

##### server\_uri

This is the URI at which to find the entity and server to send the outbound PUBLISH to. This URI is used as the request URI of the outbound PUBLISH request from Asterisk.

##### to\_uri

This is the URI that will be placed into the To header of outgoing PUBLISH messages. If no URI is specified then the URI provided in 'server\_uri' will be used.

##### transport

Note

A *transport* configured in 'pjsip.conf'. As with other 'res\_pjsip' modules, this will use the first available transport of the appropriate type if unconfigured.

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
