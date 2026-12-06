---
title: AorDetail¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/AorDetail/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AorDetail

### Synopsis

Provide details about an Address of Record (AoR) section.

### Since

13.12.0, 14.1.0

### Syntax

```
Event: AorDetail
ObjectType: <value>
ObjectName: <value>
MinimumExpiration: <value>
MaximumExpiration: <value>
DefaultExpiration: <value>
QualifyFrequency: <value>
AuthenticateQualify: <value>
MaxContacts: <value>
RemoveExisting: <value>
RemoveUnavailable: <value>
Mailboxes: <value>
OutboundProxy: <value>
SupportPath: <value>
Qualify2xxOnly: <value>
QualifyTimeout: <value>
VoicemailExtension: <value>
Contacts: <value>
TotalContacts: <value>
ContactsRegistered: <value>
EndpointName: <value>
```

##### Arguments

- `ObjectType` - The object's type. This will always be 'aor'.
- `ObjectName` - The name of this object.
- `MinimumExpiration` - Minimum keep alive time for an AoR
- `MaximumExpiration` - Maximum time to keep an AoR
- `DefaultExpiration` - Default expiration time in seconds for contacts that are dynamically bound to an AoR.
- `QualifyFrequency` - Interval at which to qualify an AoR
- `AuthenticateQualify` - Authenticates a qualify challenge response if needed
- `MaxContacts` - Maximum number of contacts that can bind to an AoR
- `RemoveExisting` - Determines whether new contacts replace existing ones.
- `RemoveUnavailable` - Determines whether new contacts should replace unavailable ones.
- `Mailboxes` - Allow subscriptions for the specified mailbox(es)
- `OutboundProxy` - Outbound proxy used when sending OPTIONS request
- `SupportPath` - Enables Path support for REGISTER requests and Route support for other requests.
- `Qualify2xxOnly` - Only qualify contact if OPTIONS request returns 2XX
- `QualifyTimeout` - Timeout for qualify
- `VoicemailExtension` - The voicemail extension to send in the NOTIFY Message-Account header
- `Contacts` - A comma-separated list of contacts associated with this AoR.
- `TotalContacts` - The total number of contacts associated with this AoR.
- `ContactsRegistered` - The number of non-permanent contacts associated with this AoR.
- `EndpointName` - The name of the endpoint associated with this information.

### Class

COMMAND

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
