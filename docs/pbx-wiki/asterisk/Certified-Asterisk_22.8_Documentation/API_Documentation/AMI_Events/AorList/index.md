---
title: AorList¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/AorList/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AorList

### Synopsis

Provide details about an Address of Record (AoR) section.

### Since

16.0.0

### Syntax

```
Event: AorList
ObjectType: <value>
ObjectName: <value>
MinimumExpiration: <value>
MaximumExpiration: <value>
DefaultExpiration: <value>
QualifyFrequency: <value>
QualifyTimeout: <value>
Qualify2xxOnly: <value>
AuthenticateQualify: <value>
MaxContacts: <value>
RemoveExisting: <value>
RemoveUnavailable: <value>
Mailboxes: <value>
VoicemailExtension: <value>
OutboundProxy: <value>
SupportPath: <value>
Contacts: <value>
```

##### Arguments

- `ObjectType` - The object's type. This will always be 'aor'.
- `ObjectName` - The name of this object.
- `MinimumExpiration` - Minimum keep alive time for an AoR
- `MaximumExpiration` - Maximum time to keep an AoR
- `DefaultExpiration` - Default expiration time in seconds for contacts that are dynamically bound to an AoR.
- `QualifyFrequency` - Interval at which to qualify an AoR
- `QualifyTimeout` - Timeout for qualify
- `Qualify2xxOnly` - Only qualify contact if OPTIONS request returns 2XX
- `AuthenticateQualify` - Authenticates a qualify challenge response if needed
- `MaxContacts` - Maximum number of contacts that can bind to an AoR
- `RemoveExisting` - Determines whether new contacts replace existing ones.
- `RemoveUnavailable` - Determines whether new contacts should replace unavailable ones.
- `Mailboxes` - Allow subscriptions for the specified mailbox(es)
- `VoicemailExtension` - The voicemail extension to send in the NOTIFY Message-Account header
- `OutboundProxy` - Outbound proxy used when sending OPTIONS request
- `SupportPath` - Enables Path support for REGISTER requests and Route support for other requests.
- `Contacts` - A comma-separated list of contacts associated with this AoR.

### Class

COMMAND

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
