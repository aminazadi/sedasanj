---
title: AttendedTransfer¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/AttendedTransfer/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AttendedTransfer

### Synopsis

Raised when an attended transfer is complete.

### Since

12.0.0

### Description

The headers in this event attempt to describe all the major details of the attended transfer. The two transferer channels and the two bridges are determined based on their chronological establishment. So consider that Alice calls Bob, and then Alice transfers the call to Voicemail. The transferer and bridge headers would be arranged as follows:

*OrigTransfererChannel*: Alice's channel in the bridge with Bob.

*OrigBridgeUniqueid*: The bridge between Alice and Bob.

*SecondTransfererChannel*: Alice's channel that called Voicemail.

*SecondBridgeUniqueid*: Not present, since a call to Voicemail has no bridge.

Now consider if the order were reversed; instead of having Alice call Bob and transfer him to Voicemail, Alice instead calls her Voicemail and transfers that to Bob. The transferer and bridge headers would be arranged as follows:

*OrigTransfererChannel*: Alice's channel that called Voicemail.

*OrigBridgeUniqueid*: Not present, since a call to Voicemail has no bridge.

*SecondTransfererChannel*: Alice's channel in the bridge with Bob.

*SecondBridgeUniqueid*: The bridge between Alice and Bob.

### Syntax

```
Event: AttendedTransfer
Result: <value>
OrigTransfererChannel: <value>
OrigTransfererChannelState: <value>
OrigTransfererChannelStateDesc: <value>
OrigTransfererCallerIDNum: <value>
OrigTransfererCallerIDName: <value>
OrigTransfererConnectedLineNum: <value>
OrigTransfererConnectedLineName: <value>
OrigTransfererLanguage: <value>
OrigTransfererAccountCode: <value>
OrigTransfererContext: <value>
OrigTransfererExten: <value>
OrigTransfererPriority: <value>
OrigTransfererUniqueid: <value>
OrigTransfererLinkedid: <value>
OrigBridgeUniqueid: <value>
OrigBridgeType: <value>
OrigBridgeTechnology: <value>
OrigBridgeCreator: <value>
OrigBridgeName: <value>
OrigBridgeNumChannels: <value>
OrigBridgeVideoSourceMode: <value>
[OrigBridgeVideoSource: <value>]
SecondTransfererChannel: <value>
SecondTransfererChannelState: <value>
SecondTransfererChannelStateDesc: <value>
SecondTransfererCallerIDNum: <value>
SecondTransfererCallerIDName: <value>
SecondTransfererConnectedLineNum: <value>
SecondTransfererConnectedLineName: <value>
SecondTransfererLanguage: <value>
SecondTransfererAccountCode: <value>
SecondTransfererContext: <value>
SecondTransfererExten: <value>
SecondTransfererPriority: <value>
SecondTransfererUniqueid: <value>
SecondTransfererLinkedid: <value>
SecondBridgeUniqueid: <value>
SecondBridgeType: <value>
SecondBridgeTechnology: <value>
SecondBridgeCreator: <value>
SecondBridgeName: <value>
SecondBridgeNumChannels: <value>
SecondBridgeVideoSourceMode: <value>
[SecondBridgeVideoSource: <value>]
DestType: <value>
DestBridgeUniqueid: <value>
DestApp: <value>
LocalOneChannel: <value>
LocalOneChannelState: <value>
LocalOneChannelStateDesc: <value>
LocalOneCallerIDNum: <value>
LocalOneCallerIDName: <value>
LocalOneConnectedLineNum: <value>
LocalOneConnectedLineName: <value>
LocalOneLanguage: <value>
LocalOneAccountCode: <value>
LocalOneContext: <value>
LocalOneExten: <value>
LocalOnePriority: <value>
LocalOneUniqueid: <value>
LocalOneLinkedid: <value>
LocalTwoChannel: <value>
LocalTwoChannelState: <value>
LocalTwoChannelStateDesc: <value>
LocalTwoCallerIDNum: <value>
LocalTwoCallerIDName: <value>
LocalTwoConnectedLineNum: <value>
LocalTwoConnectedLineName: <value>
LocalTwoLanguage: <value>
LocalTwoAccountCode: <value>
LocalTwoContext: <value>
LocalTwoExten: <value>
LocalTwoPriority: <value>
LocalTwoUniqueid: <value>
LocalTwoLinkedid: <value>
DestTransfererChannel: <value>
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
TransferTargetChannel: <value>
TransferTargetChannelState: <value>
TransferTargetChannelStateDesc: <value>
TransferTargetCallerIDNum: <value>
TransferTargetCallerIDName: <value>
TransferTargetConnectedLineNum: <value>
TransferTargetConnectedLineName: <value>
TransferTargetLanguage: <value>
TransferTargetAccountCode: <value>
TransferTargetContext: <value>
TransferTargetExten: <value>
TransferTargetPriority: <value>
TransferTargetUniqueid: <value>
TransferTargetLinkedid: <value>
```

##### Arguments

- `Result` - Indicates if the transfer was successful or if it failed.

  - `Fail` - An internal error occurred.
  - `Invalid` - Invalid configuration for transfer (e.g. Not bridged)
  - `Not Permitted` - Bridge does not permit transfers
  - `Success` - Transfer completed successfully

  Note

  A result of 'Success' does not necessarily mean that a target was successfully contacted. It means that a party was successfully placed into the dialplan at the expected location.
- `OrigTransfererChannel`
- `OrigTransfererChannelState` - A numeric code for the channel's current state, related to OrigTransfererChannelStateDesc
- `OrigTransfererChannelStateDesc`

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
- `OrigTransfererCallerIDNum`
- `OrigTransfererCallerIDName`
- `OrigTransfererConnectedLineNum`
- `OrigTransfererConnectedLineName`
- `OrigTransfererLanguage`
- `OrigTransfererAccountCode`
- `OrigTransfererContext`
- `OrigTransfererExten`
- `OrigTransfererPriority`
- `OrigTransfererUniqueid`
- `OrigTransfererLinkedid` - Uniqueid of the oldest channel associated with this channel.
- `OrigBridgeUniqueid`
- `OrigBridgeType` - The type of bridge
- `OrigBridgeTechnology` - Technology in use by the bridge
- `OrigBridgeCreator` - Entity that created the bridge if applicable
- `OrigBridgeName` - Name used to refer to the bridge by its BridgeCreator if applicable
- `OrigBridgeNumChannels` - Number of channels in the bridge
- `OrigBridgeVideoSourceMode` -

  - `none`
  - `talker`
  - `single` The video source mode for the bridge.
- `OrigBridgeVideoSource` - If there is a video source for the bridge, the unique ID of the channel that is the video source.
- `SecondTransfererChannel`
- `SecondTransfererChannelState` - A numeric code for the channel's current state, related to SecondTransfererChannelStateDesc
- `SecondTransfererChannelStateDesc`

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
- `SecondTransfererCallerIDNum`
- `SecondTransfererCallerIDName`
- `SecondTransfererConnectedLineNum`
- `SecondTransfererConnectedLineName`
- `SecondTransfererLanguage`
- `SecondTransfererAccountCode`
- `SecondTransfererContext`
- `SecondTransfererExten`
- `SecondTransfererPriority`
- `SecondTransfererUniqueid`
- `SecondTransfererLinkedid` - Uniqueid of the oldest channel associated with this channel.
- `SecondBridgeUniqueid`
- `SecondBridgeType` - The type of bridge
- `SecondBridgeTechnology` - Technology in use by the bridge
- `SecondBridgeCreator` - Entity that created the bridge if applicable
- `SecondBridgeName` - Name used to refer to the bridge by its BridgeCreator if applicable
- `SecondBridgeNumChannels` - Number of channels in the bridge
- `SecondBridgeVideoSourceMode` -

  - `none`
  - `talker`
  - `single` The video source mode for the bridge.
- `SecondBridgeVideoSource` - If there is a video source for the bridge, the unique ID of the channel that is the video source.
- `DestType` - Indicates the method by which the attended transfer completed.

  - `Bridge` - The transfer was accomplished by merging two bridges into one.
  - `App` - The transfer was accomplished by having a channel or bridge run a dialplan application.
  - `Link` - The transfer was accomplished by linking two bridges together using a local channel pair.
  - `Threeway` - The transfer was accomplished by placing all parties into a threeway call.
  - `Fail` - The transfer failed.
- `DestBridgeUniqueid` - Indicates the surviving bridge when bridges were merged to complete the transfer

  Note

  This header is only present when *DestType* is 'Bridge' or 'Threeway'
- `DestApp` - Indicates the application that is running when the transfer completes

  Note

  This header is only present when *DestType* is 'App'
- `LocalOneChannel`
- `LocalOneChannelState` - A numeric code for the channel's current state, related to LocalOneChannelStateDesc
- `LocalOneChannelStateDesc`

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
- `LocalOneCallerIDNum`
- `LocalOneCallerIDName`
- `LocalOneConnectedLineNum`
- `LocalOneConnectedLineName`
- `LocalOneLanguage`
- `LocalOneAccountCode`
- `LocalOneContext`
- `LocalOneExten`
- `LocalOnePriority`
- `LocalOneUniqueid`
- `LocalOneLinkedid` - Uniqueid of the oldest channel associated with this channel.
- `LocalTwoChannel`
- `LocalTwoChannelState` - A numeric code for the channel's current state, related to LocalTwoChannelStateDesc
- `LocalTwoChannelStateDesc`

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
- `LocalTwoCallerIDNum`
- `LocalTwoCallerIDName`
- `LocalTwoConnectedLineNum`
- `LocalTwoConnectedLineName`
- `LocalTwoLanguage`
- `LocalTwoAccountCode`
- `LocalTwoContext`
- `LocalTwoExten`
- `LocalTwoPriority`
- `LocalTwoUniqueid`
- `LocalTwoLinkedid` - Uniqueid of the oldest channel associated with this channel.
- `DestTransfererChannel` - The name of the surviving transferer channel when a transfer results in a threeway call

  Note

  This header is only present when *DestType* is 'Threeway'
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
- `TransferTargetChannel`
- `TransferTargetChannelState` - A numeric code for the channel's current state, related to TransferTargetChannelStateDesc
- `TransferTargetChannelStateDesc`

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
- `TransferTargetCallerIDNum`
- `TransferTargetCallerIDName`
- `TransferTargetConnectedLineNum`
- `TransferTargetConnectedLineName`
- `TransferTargetLanguage`
- `TransferTargetAccountCode`
- `TransferTargetContext`
- `TransferTargetExten`
- `TransferTargetPriority`
- `TransferTargetUniqueid`
- `TransferTargetLinkedid` - Uniqueid of the oldest channel associated with this channel.

### Class

CALL

### See Also

- [AMI Actions AtxFer](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/AtxFer)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
