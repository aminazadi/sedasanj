---
title: Events¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Asterisk_REST_Interface/Events_REST_API/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Events

## Since: 12.0.0

| Method | Path (Parameters are case-sensitive) | Return Model | Summary | Since |
| --- | --- | --- | --- | --- |
| GET | [/events](#eventwebsocket) | [Message](../Asterisk_REST_Data_Models#message) | WebSocket connection for events. | 12.0.0 |
| POST | [/events/user/{eventName}](#userevent) | void | Generate a user event. | 12.3.0 |
| POST | [/events/claim](#claimchannel) | void | Claim a broadcast channel for this application. | 20.17.0, 22.7.0, 23.1.0 |

---

## eventWebsocket

### Since: 12.0.0

### GET /events

WebSocket connection for events.

### Query parameters

- app: *string* - *(required)* Applications to subscribe to.
  - Allows comma separated values.
- subscribeAll: *boolean* - Subscribe to all Asterisk events. If provided, the applications listed will be subscribed to all events, effectively disabling the application specific subscriptions. Default is 'false'.

---

## userEvent

### Since: 12.3.0

### POST /events/user/{eventName}

Generate a user event.

### Path parameters

Parameters are case-sensitive. \* eventName: *string* - Event name

### Query parameters

- application: *string* - *(required)* The name of the application that will receive this event
- source: *string* - URI for event source (channel:{channelId}, bridge:{bridgeId}, endpoint:{tech}/{resource}, deviceState:{deviceName}
  - Allows comma separated values.

### Body parameter

- variables: containers - The "variables" key in the body object holds custom key/value pairs to add to the user event. Ex. { "variables": { "key": "value" } }

### Error Responses

- 404 - Application does not exist.
- 422 - Event source not found.
- 400 - Invalid even tsource URI or userevent data.

---

## claimChannel

### Since: 20.17.0, 22.7.0, 23.1.0

### POST /events/claim

Claim a broadcast channel for this application. Atomically claims a channel that is in broadcast state. Only the first claim succeeds.

### Query parameters

- channelId: *string* - *(required)* The ID of the channel to claim
- application: *string* - *(required)* The name of the application claiming the channel

### Error Responses

- 404 - Channel not found or not in broadcast state.
- 409 - Channel has already been claimed by another application.
