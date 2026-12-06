---
title: InboundRegistrationDetail - [res_pjsip_registrar]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Events/InboundRegistrationDetail/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# InboundRegistrationDetail - [res\_pjsip\_registrar]

### Synopsis

Provide details about the Address of Record (AoR) associated with a registration.

### Since

12.0.0

### Syntax

```
Event: InboundRegistrationDetail
ObjectType: <value>
ObjectName: <value>
MinimumExpiration: <value>
DefaultExpiration: <value>
QualifyTimeout: <value>
Qualify2xxOnly: <value>
Mailboxes: <value>
SupportPath: <value>
RemoveUnavailable: <value>
VoicemailExtension: <value>
MaxContacts: <value>
AuthenticateQualify: <value>
MaximumExpiration: <value>
QualifyFrequency: <value>
RemoveExisting: <value>
OutboundProxy: <value>
Contacts: <value>
Contact: <value>
```

##### Arguments

- `ObjectType` - The object's type. This will always be 'aor'.
- `ObjectName` - The name of this object.
- `MinimumExpiration` - Minimum keep alive time for an AoR
- `DefaultExpiration` - Default expiration time in seconds for contacts that are dynamically bound to an AoR.
- `QualifyTimeout` - Timeout for qualify
- `Qualify2xxOnly` - Only qualify contact if OPTIONS request returns 2XX
- `Mailboxes` - Allow subscriptions for the specified mailbox(es)
- `SupportPath` - Enables Path support for REGISTER requests and Route support for other requests.
- `RemoveUnavailable` - Determines whether new contacts should replace unavailable ones.
- `VoicemailExtension` - The voicemail extension to send in the NOTIFY Message-Account header
- `MaxContacts` - Maximum number of contacts that can bind to an AoR
- `AuthenticateQualify` - Authenticates a qualify challenge response if needed
- `MaximumExpiration` - Maximum time to keep an AoR
- `QualifyFrequency` - Interval at which to qualify an AoR
- `RemoveExisting` - Determines whether new contacts replace existing ones.
- `OutboundProxy` - Outbound proxy used when sending OPTIONS request
- `Contacts` - A comma-separated list of contacts associated with this AoR.
- `Contact` - The specific contact associated with this registration.

### Class

COMMAND

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
