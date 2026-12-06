---
title: "PJSIP Basics"
source: "https://docs.asterisk.org/Configuration/Channel-Drivers/PJSIP/"
system: "asterisk"
component: "Configuration"
version: "all"
kind: "concept"
tags: [pjsip, sip, channels, endpoints, aor, auth, transport]
last_verified: "2026-12-05"
---

# PJSIP Basics

`chan_pjsip` is the modern SIP channel driver in Asterisk (replacing `chan_sip`).
Configuration lives in `pjsip.conf` and is built from several object types.

## Object types

- **transport**: UDP/TCP/TLS/WebSocket binding (bind, port, protocol).
- **aor** (Address of Record): registration/contact storage; `max_contacts`.
- **auth**: credentials (username/password or MD5).
- **endpoint**: the SIP entity; links to aor + auth; defines codecs, context,
  direct_media, rtp_symmetric, etc.
- **identify**: maps inbound requests to an endpoint by IP/CIDR.
- **registration**: outbound registration to a provider.
- **acl**: IP access control.

## Minimal endpoint example

```
[transport-udp]
type=transport
protocol=udp
bind=0.0.0.0:5060

[100]
type=endpoint
context=from-internal
disallow=all
allow=ulaw,alaw
auth=100-auth
aors=100

[100]
type=aor
max_contacts=1

[100-auth]
type=auth
auth_type=userpass
username=100
password=secret
```

## Key endpoint options

- `context`: dialplan context for inbound calls.
- `disallow`/`allow`: codec list.
- `direct_media`: yes/no (media path).
- `rtp_symmetric`: yes for NAT.
- `force_rport`: yes for NAT.
- `rewrite_contact`: yes for NAT.
- `dtmf_mode`: rfc4733 (recommended).

## Debugging

- `pjsip set logger on` — SIP message tracing.
- `pjsip show endpoints`, `pjsip show aors`, `pjsip show registrations`.

## Official references

- https://docs.asterisk.org/Configuration/Channel-Drivers/PJSIP/
- https://docs.asterisk.org/Configuration/Channel-Drivers/PJSIP/Configuring-res_pjsip/
