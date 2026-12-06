---
title: Recordings¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Asterisk_REST_Interface/Recordings_REST_API/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Recordings

## Since: 12.0.0

| Method | Path (Parameters are case-sensitive) | Return Model | Summary | Since |
| --- | --- | --- | --- | --- |
| GET | [/recordings/stored](#liststored) | [List[StoredRecording]](../Asterisk_REST_Data_Models#storedrecording) | List recordings that are complete. | 12.0.0 |
| GET | [/recordings/stored/{recordingName}](#getstored) | [StoredRecording](../Asterisk_REST_Data_Models#storedrecording) | Get a stored recording's details. | 12.0.0 |
| DELETE | [/recordings/stored/{recordingName}](#deletestored) | void | Delete a stored recording. | 12.0.0 |
| GET | [/recordings/stored/{recordingName}/file](#getstoredfile) | [binary](../Asterisk_REST_Data_Models#binary) | Get the file associated with the stored recording. | 14.0.0 |
| POST | [/recordings/stored/{recordingName}/copy](#copystored) | [StoredRecording](../Asterisk_REST_Data_Models#storedrecording) | Copy a stored recording. | 12.5.0 |
| GET | [/recordings/live/{recordingName}](#getlive) | [LiveRecording](../Asterisk_REST_Data_Models#liverecording) | List live recordings. | 12.0.0 |
| DELETE | [/recordings/live/{recordingName}](#cancel) | void | Stop a live recording and discard it. | 12.0.0 |
| POST | [/recordings/live/{recordingName}/stop](#stop) | void | Stop a live recording and store it. | 12.0.0 |
| POST | [/recordings/live/{recordingName}/pause](#pause) | void | Pause a live recording. | 12.0.0 |
| DELETE | [/recordings/live/{recordingName}/pause](#unpause) | void | Unpause a live recording. | 12.0.0 |
| POST | [/recordings/live/{recordingName}/mute](#mute) | void | Mute a live recording. | 12.0.0 |
| DELETE | [/recordings/live/{recordingName}/mute](#unmute) | void | Unmute a live recording. | 12.0.0 |

---

## listStored

### Since: 12.0.0

### GET /recordings/stored

List recordings that are complete.

---

## getStored

### Since: 12.0.0

### GET /recordings/stored/{recordingName}

Get a stored recording's details.

### Path parameters

Parameters are case-sensitive. \* recordingName: *string* - The name of the recording

### Error Responses

- 404 - Recording not found

---

## deleteStored

### Since: 12.0.0

### DELETE /recordings/stored/{recordingName}

Delete a stored recording.

### Path parameters

Parameters are case-sensitive. \* recordingName: *string* - The name of the recording

### Error Responses

- 404 - Recording not found

---

## getStoredFile

### Since: 14.0.0

### GET /recordings/stored/{recordingName}/file

Get the file associated with the stored recording.

### Path parameters

Parameters are case-sensitive. \* recordingName: *string* - The name of the recording

### Error Responses

- 403 - The recording file could not be opened
- 404 - Recording not found

---

## copyStored

### Since: 12.5.0

### POST /recordings/stored/{recordingName}/copy

Copy a stored recording.

### Path parameters

Parameters are case-sensitive. \* recordingName: *string* - The name of the recording to copy

### Query parameters

- destinationRecordingName: *string* - *(required)* The destination name of the recording

### Error Responses

- 404 - Recording not found
- 409 - A recording with the same name already exists on the system

---

## getLive

### Since: 12.0.0

### GET /recordings/live/{recordingName}

List live recordings.

### Path parameters

Parameters are case-sensitive. \* recordingName: *string* - The name of the recording

### Error Responses

- 404 - Recording not found

---

## cancel

### Since: 12.0.0

### DELETE /recordings/live/{recordingName}

Stop a live recording and discard it.

### Path parameters

Parameters are case-sensitive. \* recordingName: *string* - The name of the recording

### Error Responses

- 404 - Recording not found

---

## stop

### Since: 12.0.0

### POST /recordings/live/{recordingName}/stop

Stop a live recording and store it.

### Path parameters

Parameters are case-sensitive. \* recordingName: *string* - The name of the recording

### Error Responses

- 404 - Recording not found

---

## pause

### Since: 12.0.0

### POST /recordings/live/{recordingName}/pause

Pause a live recording. Pausing a recording suspends silence detection, which will be restarted when the recording is unpaused. Paused time is not included in the accounting for maxDurationSeconds.

### Path parameters

Parameters are case-sensitive. \* recordingName: *string* - The name of the recording

### Error Responses

- 404 - Recording not found
- 409 - Recording not in session

---

## unpause

### Since: 12.0.0

### DELETE /recordings/live/{recordingName}/pause

Unpause a live recording.

### Path parameters

Parameters are case-sensitive. \* recordingName: *string* - The name of the recording

### Error Responses

- 404 - Recording not found
- 409 - Recording not in session

---

## mute

### Since: 12.0.0

### POST /recordings/live/{recordingName}/mute

Mute a live recording. Muting a recording suspends silence detection, which will be restarted when the recording is unmuted.

### Path parameters

Parameters are case-sensitive. \* recordingName: *string* - The name of the recording

### Error Responses

- 404 - Recording not found
- 409 - Recording not in session

---

## unmute

### Since: 12.0.0

### DELETE /recordings/live/{recordingName}/mute

Unmute a live recording.

### Path parameters

Parameters are case-sensitive. \* recordingName: *string* - The name of the recording

### Error Responses

- 404 - Recording not found
- 409 - Recording not in session
