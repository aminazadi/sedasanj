---
title: STIR_SHAKEN_ATTESTATION() - [res_stir_shaken]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/STIR_SHAKEN_ATTESTATION/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# STIR\_SHAKEN\_ATTESTATION() - [res\_stir\_shaken]

### Synopsis

Sets STIR/SHAKEN Attestation parameters on an outgoing channel.

### Since

20.17.0, 22.7.0, 23.1.0

### Description

When used on an outgoing channel, this function can override the profile on an endpoint. Currently, only the ability to suppress attestation is supported.

Example: Suppress attestation on an outgoing channel

```
same => n,Set(STIR_SHAKEN_ATTESTATION(suppress)=yes)
```

### Syntax

```
STIR_SHAKEN_ATTESTATION(field)
```

##### Arguments

- `field` - The attestation field to set. Allowable values:

  - `suppress` - When set to 'true', attestation is suppressed on the channel regardless of the profile on the endpoint.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
