---
title: BlindTransfer¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/BlindTransfer/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# BlindTransfer

### Synopsis

Raised when a blind transfer is complete.

### Since

12.0.0

### Syntax

```
Event: BlindTransfer
Result: <value>
TransfererChannel: <value>
TransfererChannelState: <value>
TransfererChannelStateDesc: <value>
TransfererCallerIDNum: <value>
TransfererCallerIDName: <value>
TransfererConnectedLineNum: <value>
TransfererConnectedLineName: <value>
TransfererLanguage: <value>
TransfererAccountCode: <value>
TransfererContext: <value>
TransfererExten: <value>
TransfererPriority: <value>
TransfererUniqueid: <value>
TransfererLinkedid: <value>
TransfereeChannel: <value>
TransfereeChannelState: <value>
TransfereeChannelStateDesc: <value>
TransfereeCallerIDNum: <value>
TransfereeCallerIDName: <value>
TransfereeConnectedLineNum: <value>
TransfereeConnectedLineName: <value>
TransfereeLanguage: <value>
TransfereeAccountCode: <value>
TransfereeContext: <value>
TransfereeExten: <value>
TransfereePriority: <value>
TransfereeUniqueid: <value>
TransfereeLinkedid: <value>
BridgeUniqueid: <value>
BridgeType: <value>
BridgeTechnology: <value>
BridgeCreator: <value>
BridgeName: <value>
BridgeNumChannels: <value>
BridgeVideoSourceMode: <value>
[BridgeVideoSource: <value>]
IsExternal: <value>
Context: <value>
Extension: <value>
```

##### Arguments

- `Result` - Indicates if the transfer was successful or if it failed.

  - `Fail` - An internal error occurred.
  - `Invalid` - Invalid configuration for transfer (e.g. Not bridged)
  - `Not Permitted` - Bridge does not permit transfers
  - `Success` - Transfer completed successfully

  Note

  A result of 'Success' does not necessarily mean that a target was successfully contacted. It means that a party was successfully placed into the dialplan at the expected location.
- `TransfererChannel`
- `TransfererChannelState` - A numeric code for the channel's current state, related to TransfererChannelStateDesc
- `TransfererChannelStateDesc`

  - `Down`
  - `Rsrvd`
  - `OffHook`
  - `Dialing`
  - `Ring`
  - `Ringing`
  - `Up`
  - `Busy`
  - `Dialing Offhook`
  - `Pre-ring`
  - `Unknown`
- `TransfererCallerIDNum`
- `TransfererCallerIDName`
- `TransfererConnectedLineNum`
- `TransfererConnectedLineName`
- `TransfererLanguage`
- `TransfererAccountCode`
- `TransfererContext`
- `TransfererExten`
- `TransfererPriority`
- `TransfererUniqueid`
- `TransfererLinkedid` - Uniqueid of the oldest channel associated with this channel.
- `TransfereeChannel`
- `TransfereeChannelState` - A numeric code for the channel's current state, related to TransfereeChannelStateDesc
- `TransfereeChannelStateDesc`

  - `Down`
  - `Rsrvd`
  - `OffHook`
  - `Dialing`
  - `Ring`
  - `Ringing`
  - `Up`
  - `Busy`
  - `Dialing Offhook`
  - `Pre-ring`
  - `Unknown`
- `TransfereeCallerIDNum`
- `TransfereeCallerIDName`
- `TransfereeConnectedLineNum`
- `TransfereeConnectedLineName`
- `TransfereeLanguage`
- `TransfereeAccountCode`
- `TransfereeContext`
- `TransfereeExten`
- `TransfereePriority`
- `TransfereeUniqueid`
- `TransfereeLinkedid` - Uniqueid of the oldest channel associated with this channel.
- `BridgeUniqueid`
- `BridgeType` - The type of bridge
- `BridgeTechnology` - Technology in use by the bridge
- `BridgeCreator` - Entity that created the bridge if applicable
- `BridgeName` - Name used to refer to the bridge by its BridgeCreator if applicable
- `BridgeNumChannels` - Number of channels in the bridge
- `BridgeVideoSourceMode` -

  - `none`
  - `talker`
  - `single` The video source mode for the bridge.
- `BridgeVideoSource` - If there is a video source for the bridge, the unique ID of the channel that is the video source.
- `IsExternal` - Indicates if the transfer was performed outside of Asterisk. For instance, a channel protocol native transfer is external. A DTMF transfer is internal.

  - `Yes`
  - `No`
- `Context` - Destination context for the blind transfer.
- `Extension` - Destination extension for the blind transfer.

### Class

CALL

### See Also

- [AMI Actions BlindTransfer](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/BlindTransfer)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
