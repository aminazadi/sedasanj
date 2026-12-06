---
title: Endpoints¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Asterisk_REST_Interface/Endpoints_REST_API/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Endpoints

## Since: 12.0.0

| Method | Path (Parameters are case-sensitive) | Return Model | Summary | Since |
| --- | --- | --- | --- | --- |
| GET | [/endpoints](#list) | [List[Endpoint]](../Asterisk_REST_Data_Models#endpoint) | List all endpoints. | 12.0.0 |
| PUT | [/endpoints/sendMessage](#sendmessage) | void | Send a message to some technology URI or endpoint. | 13.0.0 |
| POST | [/endpoints/refer](#refer) | void | Refer an endpoint or technology URI to some technology URI or endpoint. | 18.20.0, 20.5.0 |
| GET | [/endpoints/{tech}](#listbytech) | [List[Endpoint]](../Asterisk_REST_Data_Models#endpoint) | List available endoints for a given endpoint technology. | 12.0.0 |
| GET | [/endpoints/{tech}/{resource}](#get) | [Endpoint](../Asterisk_REST_Data_Models#endpoint) | Details for an endpoint. | 12.0.0 |
| PUT | [/endpoints/{tech}/{resource}/sendMessage](#sendmessagetoendpoint) | void | Send a message to some endpoint in a technology. | 13.0.0 |
| POST | [/endpoints/{tech}/{resource}/refer](#refertoendpoint) | void | Refer an endpoint or technology URI to some technology URI or endpoint. | 18.20.0, 20.5.0 |

---

## list

### Since: 12.0.0

### GET /endpoints

List all endpoints.

---

## sendMessage

### Since: 13.0.0

### PUT /endpoints/sendMessage

Send a message to some technology URI or endpoint.

### Query parameters

- to: *string* - *(required)* The endpoint resource or technology specific URI to send the message to. Valid resources are pjsip, and xmpp.
- from: *string* - *(required)* The endpoint resource or technology specific identity to send this message from. Valid resources are pjsip, and xmpp.
- body: *string* - The body of the message

### Body parameter

- variables: containers -

### Error Responses

- 400 - Invalid parameters for sending a message.
- 404 - Endpoint not found

---

## refer

### Since: 18.20.0, 20.5.0

### POST /endpoints/refer

Refer an endpoint or technology URI to some technology URI or endpoint.

### Query parameters

- to: *string* - *(required)* The endpoint resource or technology specific URI that should be referred to somewhere. Valid resource is pjsip.
- from: *string* - *(required)* The endpoint resource or technology specific identity to refer from.
- refer\_to: *string* - *(required)* The endpoint resource or technology specific URI to refer to.
- to\_self: *boolean* - If true and "refer\_to" refers to an Asterisk endpoint, the "refer\_to" value is set to point to this Asterisk endpoint - so the referee is referred to Asterisk. Otherwise, use the contact URI associated with the endpoint.

### Body parameter

- variables: containers - The "variables" key in the body object holds technology specific key/value pairs to append to the message. These can be interpreted and used by the various resource types; for example, the pjsip resource type will add the key/value pairs as SIP headers. The "display\_name" key is used by the PJSIP technology. Its value will be prepended as a display name to the Refer-To URI.

### Error Responses

- 400 - Invalid parameters for referring.
- 404 - Endpoint not found

---

## listByTech

### Since: 12.0.0

### GET /endpoints/{tech}

List available endoints for a given endpoint technology.

### Path parameters

Parameters are case-sensitive. \* tech: *string* - Technology of the endpoints (pjsip,iax2,...)

### Error Responses

- 404 - Endpoints not found

---

## get

### Since: 12.0.0

### GET /endpoints/{tech}/{resource}

Details for an endpoint.

### Path parameters

Parameters are case-sensitive. \* tech: *string* - Technology of the endpoint \* resource: *string* - ID of the endpoint

### Error Responses

- 400 - Invalid parameters for sending a message.
- 404 - Endpoints not found

---

## sendMessageToEndpoint

### Since: 13.0.0

### PUT /endpoints/{tech}/{resource}/sendMessage

Send a message to some endpoint in a technology.

### Path parameters

Parameters are case-sensitive. \* tech: *string* - Technology of the endpoint \* resource: *string* - ID of the endpoint

### Query parameters

- from: *string* - *(required)* The endpoint resource or technology specific identity to send this message from. Valid resources are pjsip and xmpp.
- body: *string* - The body of the message

### Body parameter

- variables: containers -

### Error Responses

- 400 - Invalid parameters for sending a message.
- 404 - Endpoint not found

---

## referToEndpoint

### Since: 18.20.0, 20.5.0

### POST /endpoints/{tech}/{resource}/refer

Refer an endpoint or technology URI to some technology URI or endpoint.

### Path parameters

Parameters are case-sensitive. \* tech: *string* - Technology of the endpoint \* resource: *string* - ID of the endpoint

### Query parameters

- from: *string* - *(required)* The endpoint resource or technology specific identity to refer from.
- refer\_to: *string* - *(required)* The endpoint resource or technology specific URI to refer to.
- to\_self: *boolean* - If true and "refer\_to" refers to an Asterisk endpoint, the "refer\_to" value is set to point to this Asterisk endpoint - so the referee is referred to Asterisk. Otherwise, use the contact URI associated with the endpoint.

### Body parameter

- variables: containers - The "variables" key in the body object holds technology specific key/value pairs to append to the message. These can be interpreted and used by the various resource types; for example, the pjsip resource type will add the key/value pairs as SIP headers,

### Error Responses

- 400 - Invalid parameters for referring.
- 404 - Endpoint not found
