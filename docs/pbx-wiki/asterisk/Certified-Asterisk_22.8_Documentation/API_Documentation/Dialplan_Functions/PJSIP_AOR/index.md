---
title: PJSIP_AOR()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/PJSIP_AOR/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIP\_AOR()

### Synopsis

Get information about a PJSIP AOR

### Since

13.2.0

### Description

### Syntax

```
PJSIP_AOR(name,field)
```

##### Arguments

- `name` - The name of the AOR to query.
- `field` - The configuration option for the AOR to query for. Supported options are those fields on the *aor* object in *pjsip.conf*.

  Note

  When requested with this function, the 'contact' parameter will return both permanent and dynamic contacts.

  Note

  The return value of the 'contact' parameter is one or more internal contact IDs separated by commans. To get details about the contact itself, including the URI, call the 'PJSIP\_CONTACT' dialplan function with the contact ID and the desired contact parameter.

Available Fields:

```
* `contact` - Permanent contacts assigned to AoR<br>

* `default_expiration` - Default expiration time in seconds for contacts that are dynamically bound to an AoR.<br>

* `mailboxes` - Allow subscriptions for the specified mailbox(es)<br>

* `voicemail_extension` - The voicemail extension to send in the NOTIFY Message-Account header<br>

* `maximum_expiration` - Maximum time to keep an AoR<br>

* `max_contacts` - Maximum number of contacts that can bind to an AoR<br>

* `minimum_expiration` - Minimum keep alive time for an AoR<br>

* `remove_existing` - Determines whether new contacts replace existing ones.<br>

* `remove_unavailable` - Determines whether new contacts should replace unavailable ones.<br>

* `type` - Must be of type 'aor'.<br>

* `qualify_frequency` - Interval at which to qualify an AoR<br>

* `qualify_timeout` - Timeout for qualify<br>

* `qualify_2xx_only` - Only qualify contact if OPTIONS request returns 2XX<br>

* `authenticate_qualify` - Authenticates a qualify challenge response if needed<br>

* `outbound_proxy` - Outbound proxy used when sending OPTIONS request<br>

* `support_path` - Enables Path support for REGISTER requests and Route support for other requests.<br>
```

### See Also

- [Dialplan Functions PJSIP\_CONTACT](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/PJSIP_CONTACT)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
