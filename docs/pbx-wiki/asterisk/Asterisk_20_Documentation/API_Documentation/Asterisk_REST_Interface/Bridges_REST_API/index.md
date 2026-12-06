---
title: Bridges¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Asterisk_REST_Interface/Bridges_REST_API/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Bridges

## Since: 12.0.0

| Method | Path (Parameters are case-sensitive) | Return Model | Summary | Since |
| --- | --- | --- | --- | --- |
| GET | [/bridges](#list) | [List[Bridge]](../Asterisk_REST_Data_Models#bridge) | List all active bridges in Asterisk. | 12.0.0 |
| POST | [/bridges](#create) | [Bridge](../Asterisk_REST_Data_Models#bridge) | Create a new bridge. | 12.0.0 |
| POST | [/bridges/{bridgeId}](#createwithid) | [Bridge](../Asterisk_REST_Data_Models#bridge) | Create a new bridge. | 12.2.0 |
| GET | [/bridges/{bridgeId}](#get) | [Bridge](../Asterisk_REST_Data_Models#bridge) | Get bridge details. | 12.0.0 |
| DELETE | [/bridges/{bridgeId}](#destroy) | void | Shut down a bridge. | 12.0.0 |
| GET | [/bridges/{bridgeId}/variable](#getbridgevar) | [Variable](../Asterisk_REST_Data_Models#variable) | Get the value of a bridge variable or function. | 20.20.0, 22.10.0, 23.4.0 |
| POST | [/bridges/{bridgeId}/variable](#setbridgevar) | void | Set the value of a bridge variable or function. | 20.20.0, 22.10.0, 23.4.0 |
| GET | [/bridges/{bridgeId}/variables](#getbridgevars) | [Variables](../Asterisk_REST_Data_Models#variables) | Get the value of multiple bridge variables or functions. | 20.20.0, 22.10.0, 23.4.0 |
| POST | [/bridges/{bridgeId}/variables](#setbridgevars) | void | Set the values of multiple bridge variables or functions. | 20.20.0, 22.10.0, 23.4.0 |
| POST | [/bridges/{bridgeId}/addChannel](#addchannel) | void | Add a channel to a bridge. | 12.0.0 |
| POST | [/bridges/{bridgeId}/removeChannel](#removechannel) | void | Remove a channel from a bridge. | 12.0.0 |
| POST | [/bridges/{bridgeId}/videoSource/{channelId}](#setvideosource) | void | Set a channel as the video source in a multi-party mixing bridge. This operation has no effect on bridges with two or fewer participants. | 13.13.0, 14.2.0 |
| DELETE | [/bridges/{bridgeId}/videoSource](#clearvideosource) | void | Removes any explicit video source in a multi-party mixing bridge. This operation has no effect on bridges with two or fewer participants. When no explicit video source is set, talk detection will be used to determine the active video stream. | 13.13.0, 14.2.0 |
| POST | [/bridges/{bridgeId}/moh](#startmoh) | void | Play music on hold to a bridge or change the MOH class that is playing. | 12.0.0 |
| DELETE | [/bridges/{bridgeId}/moh](#stopmoh) | void | Stop playing music on hold to a bridge. | 12.0.0 |
| POST | [/bridges/{bridgeId}/play](#play) | [Playback](../Asterisk_REST_Data_Models#playback) | Start playback of media on a bridge. | 12.0.0 |
| POST | [/bridges/{bridgeId}/play/{playbackId}](#playwithid) | [Playback](../Asterisk_REST_Data_Models#playback) | Start playback of media on a bridge. | 12.3.0 |
| POST | [/bridges/{bridgeId}/record](#record) | [LiveRecording](../Asterisk_REST_Data_Models#liverecording) | Start a recording. | 12.0.0 |

---

## list

### Since: 12.0.0

### GET /bridges

List all active bridges in Asterisk.

---

## create

### Since: 12.0.0

### POST /bridges

Create a new bridge. This bridge persists until it has been shut down, or Asterisk has been shut down.

### Query parameters

- type: *string* - Comma separated list of bridge type attributes (mixing, holding, dtmf\_events, proxy\_media, video\_sfu, video\_single, sdp\_label).
- bridgeId: *string* - Unique ID to give to the bridge being created.
- name: *string* - Name to give to the bridge being created.

### Body parameter

- variables: containers - The "variables" key in the body object holds variable key/value pairs to set on the bridge on creation. Each variable is an object containing "value" (string) and optional "report\_events" (boolean) to include updates for that variable in bridge events (defaults to false). Ex. { "name": "SupportBridge", "variables": { "Bridge\_State": { "value": "WaitingForAgent", "report\_events": true } } }

### Error Responses

- 409 - Bridge with the same bridgeId already exists

---

## createWithId

### Since: 12.2.0

### POST /bridges/{bridgeId}

Create a new bridge. This bridge persists until it has been shut down, or Asterisk has been shut down.

### Path parameters

Parameters are case-sensitive. \* bridgeId: *string* - Unique ID to give to the bridge being created.

### Query parameters

- type: *string* - Comma separated list of bridge type attributes (mixing, holding, dtmf\_events, proxy\_media, video\_sfu, video\_single, sdp\_label) to set.
- name: *string* - Set the name of the bridge.

### Body parameter

- variables: containers - The "variables" key in the body object holds variable key/value pairs to set on the bridge on creation. Each variable is an object containing "value" (string) and optional "report\_events" (boolean) to include updates for that variable in bridge events (defaults to false). Ex. { "name": "SupportBridge", "variables": { "Bridge\_State": { "value": "WaitingForAgent", "report\_events": true } } }

### Error Responses

- 409 - Bridge with the same bridgeId already exists

---

## get

### Since: 12.0.0

### GET /bridges/{bridgeId}

Get bridge details.

### Path parameters

Parameters are case-sensitive. \* bridgeId: *string* - Bridge's id

### Error Responses

- 404 - Bridge not found

---

## destroy

### Since: 12.0.0

### DELETE /bridges/{bridgeId}

Shut down a bridge. If any channels are in this bridge, they will be removed and resume whatever they were doing beforehand.

### Path parameters

Parameters are case-sensitive. \* bridgeId: *string* - Bridge's id

### Error Responses

- 404 - Bridge not found

---

## getBridgeVar

### Since: 20.20.0, 22.10.0, 23.4.0

### GET /bridges/{bridgeId}/variable

Get the value of a bridge variable or function.

### Path parameters

Parameters are case-sensitive. \* bridgeId: *string* - Bridge's id

### Query parameters

- variable: *string* - *(required)* The bridge variable or function to get

### Error Responses

- 400 - Missing variable parameter.
- 404 - Bridge or variable not found
- 409 - Bridge not in a Stasis application

---

## setBridgeVar

### Since: 20.20.0, 22.10.0, 23.4.0

### POST /bridges/{bridgeId}/variable

Set the value of a bridge variable or function.

### Path parameters

Parameters are case-sensitive. \* bridgeId: *string* - Bridge's id

### Query parameters

- variable: *string* - *(required)* The bridge variable or function to set
- value: *string* - The value to set the variable to
- report\_events: *boolean* - Whether this variable should be included in bridge events. Defaults to false.

### Error Responses

- 400 - Missing variable parameter.
- 404 - Bridge not found
- 409 - Bridge not in a Stasis application

---

## getBridgeVars

### Since: 20.20.0, 22.10.0, 23.4.0

### GET /bridges/{bridgeId}/variables

Get the value of multiple bridge variables or functions.

### Path parameters

Parameters are case-sensitive. \* bridgeId: *string* - Bridge's id

### Query parameters

- variables: *string* - *(required)* The bridge variables or functions to get
  - Allows comma separated values.

### Error Responses

- 400 - Missing variables parameter.
- 404 - Bridge or variable not found
- 409 - Bridge not in a Stasis application

---

## setBridgeVars

### Since: 20.20.0, 22.10.0, 23.4.0

### POST /bridges/{bridgeId}/variables

Set the values of multiple bridge variables or functions.

### Path parameters

Parameters are case-sensitive. \* bridgeId: *string* - Bridge's id

### Body parameter

- variables: containers - *(required)* The "variables" key in the body object holds variable key/value pairs to set on the bridge. Each variable value may be either a string or an object containing "value" (string) and optional "report\_events" (boolean) to include updates for that variable in bridge events (defaults to false). Ex. { "variables": { "Bridge\_State": "WaitingForAgent", "Support\_Level": { "value": "Premium", "report\_events": true } } }

### Error Responses

- 400 - Missing variables parameter.
- 404 - Bridge not found
- 409 - Bridge not in a Stasis application

---

## addChannel

### Since: 12.0.0

### POST /bridges/{bridgeId}/addChannel

Add a channel to a bridge.

### Path parameters

Parameters are case-sensitive. \* bridgeId: *string* - Bridge's id

### Query parameters

- channel: *string* - *(required)* Ids of channels to add to bridge
  - Allows comma separated values.
- role: *string* - Channel's role in the bridge
- absorbDTMF: *boolean* - Absorb DTMF coming from this channel, preventing it to pass through to the bridge
- mute: *boolean* - Mute audio from this channel, preventing it to pass through to the bridge
- inhibitConnectedLineUpdates: *boolean* - Do not present the identity of the newly connected channel to other bridge members

### Error Responses

- 400 - Channel not found
- 404 - Bridge not found
- 409 - Bridge not in Stasis application; Channel currently recording
- 422 - Channel not in Stasis application

---

## removeChannel

### Since: 12.0.0

### POST /bridges/{bridgeId}/removeChannel

Remove a channel from a bridge.

### Path parameters

Parameters are case-sensitive. \* bridgeId: *string* - Bridge's id

### Query parameters

- channel: *string* - *(required)* Ids of channels to remove from bridge
  - Allows comma separated values.

### Error Responses

- 400 - Channel not found
- 404 - Bridge not found
- 409 - Bridge not in Stasis application
- 422 - Channel not in this bridge

---

## setVideoSource

### Since: 13.13.0, 14.2.0

### POST /bridges/{bridgeId}/videoSource/{channelId}

Set a channel as the video source in a multi-party mixing bridge. This operation has no effect on bridges with two or fewer participants.

### Path parameters

Parameters are case-sensitive. \* bridgeId: *string* - Bridge's id \* channelId: *string* - Channel's id

### Error Responses

- 404 - Bridge or Channel not found
- 409 - Channel not in Stasis application
- 422 - Channel not in this Bridge

---

## clearVideoSource

### Since: 13.13.0, 14.2.0

### DELETE /bridges/{bridgeId}/videoSource

Removes any explicit video source in a multi-party mixing bridge. This operation has no effect on bridges with two or fewer participants. When no explicit video source is set, talk detection will be used to determine the active video stream.

### Path parameters

Parameters are case-sensitive. \* bridgeId: *string* - Bridge's id

### Error Responses

- 404 - Bridge not found

---

## startMoh

### Since: 12.0.0

### POST /bridges/{bridgeId}/moh

Play music on hold to a bridge or change the MOH class that is playing.

### Path parameters

Parameters are case-sensitive. \* bridgeId: *string* - Bridge's id

### Query parameters

- mohClass: *string* - Channel's id

### Error Responses

- 404 - Bridge not found
- 409 - Bridge not in Stasis application

---

## stopMoh

### Since: 12.0.0

### DELETE /bridges/{bridgeId}/moh

Stop playing music on hold to a bridge. This will only stop music on hold being played via POST bridges/{bridgeId}/moh.

### Path parameters

Parameters are case-sensitive. \* bridgeId: *string* - Bridge's id

### Error Responses

- 404 - Bridge not found
- 409 - Bridge not in Stasis application

---

## play

### Since: 12.0.0

### POST /bridges/{bridgeId}/play

Start playback of media on a bridge. The media URI may be any of a number of URI's. Currently sound:, recording:, number:, digits:, characters:, and tone: URI's are supported. This operation creates a playback resource that can be used to control the playback of media (pause, rewind, fast forward, etc.)

### Path parameters

Parameters are case-sensitive. \* bridgeId: *string* - Bridge's id

### Query parameters

- media: *string* - *(required)* Media URIs to play.
  - Allows comma separated values.
- announcer\_format: *string* - Format of the 'Anouncer' channel attached to the bridge. Defaults to the format of the channel in the bridge with the highest sampe rate.
- lang: *string* - For sounds, selects language for sound.
- offsetms: *int* - Number of milliseconds to skip before playing. Only applies to the first URI if multiple media URIs are specified.
  - Allowed range: Min: 0; Max: None
- skipms: *int* - Number of milliseconds to skip for forward/reverse operations.
  - Default: 3000
  - Allowed range: Min: 0; Max: None
- playbackId: *string* - Playback Id.

### Error Responses

- 404 - Bridge not found
- 409 - Bridge not in a Stasis application
- 422 - The format specified is unknown on this system

---

## playWithId

### Since: 12.3.0

### POST /bridges/{bridgeId}/play/{playbackId}

Start playback of media on a bridge. The media URI may be any of a number of URI's. Currently sound:, recording:, number:, digits:, characters:, and tone: URI's are supported. This operation creates a playback resource that can be used to control the playback of media (pause, rewind, fast forward, etc.)

### Path parameters

Parameters are case-sensitive. \* bridgeId: *string* - Bridge's id \* playbackId: *string* - Playback ID.

### Query parameters

- media: *string* - *(required)* Media URIs to play.
  - Allows comma separated values.
- announcer\_format: *string* - Format of the 'Anouncer' channel attached to the bridge. Defaults to the format of the channel in the bridge with the highest sampe rate.
- lang: *string* - For sounds, selects language for sound.
- offsetms: *int* - Number of milliseconds to skip before playing. Only applies to the first URI if multiple media URIs are specified.
  - Allowed range: Min: 0; Max: None
- skipms: *int* - Number of milliseconds to skip for forward/reverse operations.
  - Default: 3000
  - Allowed range: Min: 0; Max: None

### Error Responses

- 404 - Bridge not found
- 409 - Bridge not in a Stasis application
- 422 - The format specified is unknown on this system

---

## record

### Since: 12.0.0

### POST /bridges/{bridgeId}/record

Start a recording. This records the mixed audio from all channels participating in this bridge.

### Path parameters

Parameters are case-sensitive. \* bridgeId: *string* - Bridge's id

### Query parameters

- name: *string* - *(required)* Recording's filename
- format: *string* - *(required)* Format to encode audio in
- recorder\_format: *string* - Format of the 'Recorder' channel attached to the bridge. Defaults to the same format as the 'format' parameter.
- maxDurationSeconds: *int* - Maximum duration of the recording, in seconds. 0 for no limit.
  - Allowed range: Min: 0; Max: None
- maxSilenceSeconds: *int* - Maximum duration of silence, in seconds. 0 for no limit.
  - Allowed range: Min: 0; Max: None
- ifExists: *string* - Action to take if a recording with the same name already exists.
  - Default: fail
  - Allowed values: fail, overwrite, append
- beep: *boolean* - Play beep when recording begins
- terminateOn: *string* - DTMF input to terminate recording.
  - Default: none
  - Allowed values: none, any, \*, #

### Error Responses

- 400 - Invalid parameters
- 404 - Bridge not found
- 409 - Bridge is not in a Stasis application; A recording with the same name already exists on the system and can not be overwritten because it is in progress or ifExists=fail
- 422 - The format specified is unknown on this system
