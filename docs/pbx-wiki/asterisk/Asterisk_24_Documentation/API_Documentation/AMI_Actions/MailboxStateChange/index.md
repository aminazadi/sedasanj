---
title: MailboxStateChange - [res_manager_devicestate]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Actions/MailboxStateChange/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MailboxStateChange - [res\_manager\_devicestate]

### Synopsis

Set mailbox state

### Since

24.1.0, 23.7.0, 22.13.0, 20.23.0

### Description

Sets a mailbox's state.

This can be used to manually synchronize the mailbox state of remote mailboxes. It should NOT be used to set the mailbox state of local mailboxes.

Note this differs from the 'MWIUpdate' action, which is more heavyweight and depends on 'res\_mwi\_external'.

### Syntax

```
Action: MailboxStateChange
ActionID: <value>
Mailbox: <value>
NewMessages: <value>
OldMessages: <value>
EntityID: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Mailbox` - The name of the mailbox (with optional context).
- `NewMessages` - The number of new messages.
- `OldMessages` - The number of old messages.
- `EntityID` - The Entity ID of the remote Asterisk system that originated this mailbox state update.  
   If the Entity ID provided matches the local Asterisk system's Entity ID, the update will be rejected.

### See Also

- [AMI Actions DeviceStateChange](/Asterisk_24_Documentation/API_Documentation/AMI_Actions/DeviceStateChange)
- [AMI Actions MWIUpdate](/Asterisk_24_Documentation/API_Documentation/AMI_Actions/MWIUpdate)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
