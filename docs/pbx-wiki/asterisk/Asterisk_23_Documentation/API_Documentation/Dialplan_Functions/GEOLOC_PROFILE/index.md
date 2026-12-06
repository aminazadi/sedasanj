---
title: GEOLOC_PROFILE() - [res_geolocation]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/GEOLOC_PROFILE/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# GEOLOC\_PROFILE() - [res\_geolocation]

### Synopsis

Get or Set a field in a geolocation profile

### Since

16.28.0, 18.14.0, 19.6.0

### Description

When used to set a parameter on a profile, if the profile doesn't already exist, a new one will be created automatically.

The '${GEOLOCPROFILESTATUS}' channel variable will be set with a return code indicating the result of the operation. Possible values are:

- `0` - Success
- `-1` - No or not enough parameters were supplied
- `-2` - There was an internal error finding or creating a profile
- `-3` - There was an issue specific to the parameter specified (value not valid or parameter name not found, etc.)

### Syntax

```
GEOLOC_PROFILE(parameter[,options])
```

##### Arguments

- `parameter` - The profile parameter to operate on. The following fields from the Location and Profile objects are supported.

  - `id`
  - `location_reference`
  - `method`
  - `allow_routing_use`
  - `profile_precedence`
  - `format`
  - `pidf_element`
  - `pidf_element_id`
  - `location_source`
  - `notes`
  - `location_info`
  - `location_info_refinement`
  - `location_variables`
  - `effective_location`
  - `usage_rules`
  - `confidence`
  - `device_id` Additionally, the 'inheritable' field may be set to 'true' or 'false' to control whether the profile will be passed to the outgoing channel.
- `options`

  - `a` - Append provided value to the specified parameter instead of replacing the existing value. This only applies to variable list parameters like 'location\_info\_refinement'.
  - `r` - Before reading or after writing the specified parameter, re-resolve the 'effective\_location' and 'usage\_rules' parameters using the 'location\_variables' parameter and the variables set on the channel in effect at the time this function is called.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
