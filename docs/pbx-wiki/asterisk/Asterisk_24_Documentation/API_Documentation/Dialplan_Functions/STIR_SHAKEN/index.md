---
title: STIR_SHAKEN() - [res_stir_shaken]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/STIR_SHAKEN/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# STIR\_SHAKEN() - [res\_stir\_shaken]

### Synopsis

Gets the number of STIR/SHAKEN results or a specific STIR/SHAKEN value from a result on the channel.

### Since

16.15.0

### Description

This function will either return the number of STIR/SHAKEN identities, or return information on the specified identity. To get the number of identities, just pass 'count' as the only parameter to the function. If you want to get information on a specific STIR/SHAKEN identity, you can get the number of identities and then pass an index as the first parameter and one of the values you would like to retrieve as the second parameter.

Example: Get count and retrieve value

```
same => n,NoOp(Number of STIR/SHAKEN identities: ${STIR_SHAKEN(count)})
same => n,NoOp(Identity ${STIR_SHAKEN(0, identity)} has attestation level ${STIR_SHAKEN(0, attestation)})
```

### Syntax

```
STIR_SHAKEN(index[,value])
```

##### Arguments

- `index` - The index of the STIR/SHAKEN result to get. If only 'count' is passed in, gets the number of STIR/SHAKEN results instead.
- `value` - The value to get from the STIR/SHAKEN result. Only used when an index is passed in (instead of 'count'). Allowable values:

  - `identity`
  - `attestation`
  - `verify_result`

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
