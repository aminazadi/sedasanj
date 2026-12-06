---
title: 'res_pjsip_config_wizard: Module that provides simple configuration wizard
  capabilities.¶'
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Module_Configuration/res_pjsip_config_wizard/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# res\_pjsip\_config\_wizard: Module that provides simple configuration wizard capabilities.

This configuration documentation is for functionality provided by res\_pjsip\_config\_wizard.

## Overview

*PJSIP Configuration Wizard*

This module allows creation of common PJSIP configuration scenarios without having to specify individual endpoint, aor, auth, identify and registration objects.

For example, the following configuration snippet would create the endpoint, aor, contact, auth and phoneprov objects necessary for a phone to get phone provisioning information, register, and make and receive calls. A hint is also created in the default context for extension 1000.

Example: myphone

```
[myphone]
type = wizard
sends_auth = no
accepts_auth = yes
sends_registrations = no
accepts_registrations = yes
has_phoneprov = yes
transport = ipv4
has_hint = yes
hint_exten = 1000
inbound_auth/username = testname
inbound_auth/password = test password
endpoint/allow = ulaw
endpoint/context = default
phoneprov/MAC = 001122aa4455
phoneprov/PROFILE = profile1
```

The first 8 items are specific to the wizard. The rest of the items are passed verbatim to the underlying objects.  

The following configuration snippet would create the endpoint, aor, contact, auth, identify and registration objects necessary for a trunk to another pbx or ITSP that requires registration.

Example: mytrunk

```
[mytrunk]
type = wizard
sends_auth = yes
accepts_auth = no
sends_registrations = yes
accepts_registrations = no
transport = ipv4
remote_hosts = sip1.myitsp.com:5060,sip2.myitsp.com:5060
outbound_auth/username = testname
outbound_auth/password = test password
endpoint/allow = ulaw
endpoint/context = default
```

Of course, any of the items in either example could be placed into templates and shared among wizard objects.  

For more information, visit:

https://docs.asterisk.org/Configuration/Channel-Drivers/SIP/Configuring-res\_pjsip/PJSIP-Configuration-Wizard/

## Configuration File: pjsip\_wizard.conf

### [wizard]: Provides config wizard.

For more information, visit:

https://docs.asterisk.org/Configuration/Channel-Drivers/SIP/Configuring-res\_pjsip/PJSIP-Configuration-Wizard/

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| [accepts\_auth](#accepts_auth) |  | no |  | Accept incoming authentication from remote hosts. |  |
| [accepts\_registrations](#accepts_registrations) |  | no |  | Accept inbound registration from remote hosts. |  |
| [aor/\*](#aor/*) |  |  |  | Variables to be passed directly to the aor. |  |
| [client\_uri\_pattern](#client_uri_pattern) |  | sip:USERNAMEREMOTE\_HOST |  | A pattern to use for constructing outbound registration client\_uris. |  |
| [contact\_pattern](#contact_pattern) |  | sip:REMOTE\_HOST |  | A pattern to use for constructing outbound contact uris. |  |
| endpoint/\* |  |  |  | Variables to be passed directly to the endpoint. |  |
| [has\_hint](#has_hint) |  | no |  | Create hint and optionally a default application. |  |
| [has\_phoneprov](#has_phoneprov) |  | no |  | Create a phoneprov object for this endpoint. |  |
| [hint\_application](#hint_application) |  |  |  | Application to call when 'hint\_exten' is dialed. |  |
| [hint\_context](#hint_context) |  | endpoint/context or 'default' |  | The context in which to place hints. |  |
| [hint\_exten](#hint_exten) |  |  |  | Extension to map a PJSIP hint to. |  |
| [identify/\*](#identify/*) |  |  |  | Variables to be passed directly to the identify. |  |
| inbound\_auth/\* |  |  |  | Variables to be passed directly to the inbound auth. |  |
| outbound\_auth/\* |  |  |  | Variables to be passed directly to the outbound auth. |  |
| [outbound\_proxy](#outbound_proxy) |  |  |  | Shortcut for specifying proxy on individual objects. |  |
| [phoneprov/\*](#phoneprov/*) |  |  |  | Variables to be passed directly to the phoneprov object. |  |
| registration/\* |  |  |  | Variables to be passed directly to the outbound registrations. |  |
| [remote\_hosts](#remote_hosts) |  |  |  | List of remote hosts. |  |
| [sends\_auth](#sends_auth) |  | no |  | Send outbound authentication to remote hosts. |  |
| [sends\_line\_with\_registrations](#sends_line_with_registrations) |  | no |  | Sets "line" and "endpoint parameters on registrations. |  |
| [sends\_registrations](#sends_registrations) |  | no |  | Send outbound registrations to remote hosts. |  |
| [server\_uri\_pattern](#server_uri_pattern) |  | sip:REMOTE\_HOST |  | A pattern to use for constructing outbound registration server\_uris. |  |
| [transport](#transport) |  |  |  | The name of a transport to use for this object. |  |
| type |  |  |  | Must be 'wizard'. |  |

#### Configuration Option Descriptions

##### accepts\_auth

At least inbound\_auth/username is required.

##### accepts\_registrations

An AOR with dynamic contacts will be created. If the number of contacts nneds to be limited, set aor/max\_contacts.

##### aor/\*

If an aor/contact is explicitly defined then remote\_hosts will not be used to create contacts automatically.

##### client\_uri\_pattern

The literals '${REMOTE\_HOST}' and '${USERNAME}' will be substituted with the appropriate remote\_host and outbound\_auth/username.

##### contact\_pattern

The literal '${REMOTE\_HOST}' will be substituted with the appropriate remote\_host for each contact.

##### has\_hint

Create hint and optionally a default application.

##### has\_phoneprov

A phoneprov object will be created. phoneprov/MAC must be specified.

##### hint\_application

Ignored if 'hint\_exten' isn't specified otherwise will create the following priority 1 extension in 'hint\_context':

'exten => ,1,'

You can specify any valid extensions.conf application expression.

Example: Valid expressions

```
Dial(${HINT})
Gosub(stdexten,${EXTEN},1(${HINT}))
```

Any extensions.conf style variables specified are passed directly to the dialplan.  

Normal dialplan precedence rules apply so if there's already a priority 1 application for this specific extension in 'hint\_context', this one will be ignored. For more information, visit:

https://docs.asterisk.org/Configuration/Channel-Drivers/SIP/Configuring-res\_pjsip/PJSIP-Configuration-Wizard/

##### hint\_context

Ignored if 'hint\_exten' is not specified otherwise specifies the context into which the dialplan hints will be placed. If not specified, defaults to the endpoint's context or 'default' if that isn't found.

##### hint\_exten

Will create the following entry in 'hint\_context':

'exten => ,hint,PJSIP/'

Normal dialplan precedence rules apply so if there's already a hint for this extension in 'hint\_context', this one will be ignored. For more information, visit:

https://docs.asterisk.org/Configuration/Channel-Drivers/SIP/Configuring-res\_pjsip/PJSIP-Configuration-Wizard/

##### identify/\*

If an identify/match is explicitly defined then remote\_hosts will not be used to create matches automatically.

##### outbound\_proxy

Shortcut for specifying endpoint/outbound\_proxy, aor/outbound\_proxy, and registration/outbound\_proxy individually.

##### phoneprov/\*

To activate phoneprov, at least phoneprov/MAC must be set.

##### remote\_hosts

A comma-separated list of remote hosts in the form of *host*[:*port*]. If set, an aor static contact and an identify match will be created for each entry in the list. If send\_registrations is also set, a registration will also be created for each.

##### sends\_auth

At least outbound\_auth/username is required.

##### sends\_line\_with\_registrations

Setting this to true will cause the wizard to skip the creation of an identify object to match incoming requests to the endpoint and instead add the line and endpoint parameters to the outbound registration object.

##### sends\_registrations

remote\_hosts is required and a registration object will be created for each host in the remote \_hosts string. If authentication is required, sends\_auth and an outbound\_auth/username must also be supplied.

##### server\_uri\_pattern

The literal '${REMOTE\_HOST}' will be substituted with the appropriate remote\_host for each registration.

##### transport

If not specified, the default will be used.

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
