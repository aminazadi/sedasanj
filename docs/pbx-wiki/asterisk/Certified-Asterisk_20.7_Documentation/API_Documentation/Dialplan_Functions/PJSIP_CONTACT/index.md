---
title: PJSIP_CONTACT()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/PJSIP_CONTACT/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIP\_CONTACT()

### Synopsis

Get information about a PJSIP contact

### Description

### Syntax

```
PJSIP_CONTACT(name,field)
```

##### Arguments

- `name` - The name of the contact to query.
- `field` - The configuration option for the contact to query for. Supported options are those fields on the *contact* object.

  - `type` - Must be of type 'contact'.
  - `uri` - SIP URI to contact peer
  - `expiration_time` - Time to keep alive a contact
  - `qualify_frequency` - Interval at which to qualify a contact
  - `qualify_timeout` - Timeout for qualify
  - `authenticate_qualify` - Authenticates a qualify challenge response if needed
  - `outbound_proxy` - Outbound proxy used when sending OPTIONS request
  - `path` - Stored Path vector for use in Route headers on outgoing requests.
  - `user_agent` - User-Agent header from registration.
  - `endpoint` - Endpoint name
  - `reg_server` - Asterisk Server name
  - `via_addr` - IP-address of the last Via header from registration.
  - `via_port` - IP-port of the last Via header from registration.
  - `call_id` - Call-ID header from registration.
  - `prune_on_boot` - A contact that cannot survive a restart/boot.
  - `rtt` - The RTT of the last qualify
  - `status` - Status of the contact

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
