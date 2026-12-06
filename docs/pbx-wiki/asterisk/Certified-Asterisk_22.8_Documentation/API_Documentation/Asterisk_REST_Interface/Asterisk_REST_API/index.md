---
title: Asterisk¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Asterisk_REST_Interface/Asterisk_REST_API/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Asterisk

## Since: 12.0.0

| Method | Path (Parameters are case-sensitive) | Return Model | Summary | Since |
| --- | --- | --- | --- | --- |
| GET | [/asterisk/config/dynamic/{configClass}/{objectType}/{id}](#getobject) | [List[ConfigTuple]](../Asterisk_REST_Data_Models#configtuple) | Retrieve a dynamic configuration object. | 13.5.0 |
| PUT | [/asterisk/config/dynamic/{configClass}/{objectType}/{id}](#updateobject) | [List[ConfigTuple]](../Asterisk_REST_Data_Models#configtuple) | Create or update a dynamic configuration object. | 13.5.0 |
| DELETE | [/asterisk/config/dynamic/{configClass}/{objectType}/{id}](#deleteobject) | void | Delete a dynamic configuration object. | 13.5.0 |
| GET | [/asterisk/info](#getinfo) | [AsteriskInfo](../Asterisk_REST_Data_Models#asteriskinfo) | Gets Asterisk system information. | 12.0.0 |
| GET | [/asterisk/ping](#ping) | [AsteriskPing](../Asterisk_REST_Data_Models#asteriskping) | Response pong message. | 13.25.0, 16.2.0 |
| GET | [/asterisk/modules](#listmodules) | [List[Module]](../Asterisk_REST_Data_Models#module) | List Asterisk modules. | 13.5.0 |
| GET | [/asterisk/modules/{moduleName}](#getmodule) | [Module](../Asterisk_REST_Data_Models#module) | Get Asterisk module information. | 13.5.0 |
| POST | [/asterisk/modules/{moduleName}](#loadmodule) | void | Load an Asterisk module. | 13.5.0 |
| DELETE | [/asterisk/modules/{moduleName}](#unloadmodule) | void | Unload an Asterisk module. | 13.5.0 |
| PUT | [/asterisk/modules/{moduleName}](#reloadmodule) | void | Reload an Asterisk module. | 13.5.0 |
| GET | [/asterisk/logging](#listlogchannels) | [List[LogChannel]](../Asterisk_REST_Data_Models#logchannel) | Gets Asterisk log channel information. | 13.6.0 |
| POST | [/asterisk/logging/{logChannelName}](#addlog) | void | Adds a log channel. | 13.6.0 |
| DELETE | [/asterisk/logging/{logChannelName}](#deletelog) | void | Deletes a log channel. | 13.6.0 |
| PUT | [/asterisk/logging/{logChannelName}/rotate](#rotatelog) | void | Rotates a log channel. | 13.6.0 |
| GET | [/asterisk/variable](#getglobalvar) | [Variable](../Asterisk_REST_Data_Models#variable) | Get the value of a global variable. | 12.0.0 |
| POST | [/asterisk/variable](#setglobalvar) | void | Set the value of a global variable. | 12.0.0 |

---

## getObject

### Since: 13.5.0

### GET /asterisk/config/dynamic/{configClass}/{objectType}/{id}

Retrieve a dynamic configuration object.

### Path parameters

Parameters are case-sensitive. \* configClass: *string* - The configuration class containing dynamic configuration objects. \* objectType: *string* - The type of configuration object to retrieve. \* id: *string* - The unique identifier of the object to retrieve.

### Error Responses

- 404 - {configClass|objectType|id} not found

---

## updateObject

### Since: 13.5.0

### PUT /asterisk/config/dynamic/{configClass}/{objectType}/{id}

Create or update a dynamic configuration object.

### Path parameters

Parameters are case-sensitive. \* configClass: *string* - The configuration class containing dynamic configuration objects. \* objectType: *string* - The type of configuration object to create or update. \* id: *string* - The unique identifier of the object to create or update.

### Body parameter

- fields: containers - The body object should have a value that is a list of ConfigTuples, which provide the fields to update. Ex. [ { "attribute": "directmedia", "value": "false" } ]

### Error Responses

- 400 - Bad request body
- 403 - Could not create or update object
- 404 - {configClass|objectType} not found

---

## deleteObject

### Since: 13.5.0

### DELETE /asterisk/config/dynamic/{configClass}/{objectType}/{id}

Delete a dynamic configuration object.

### Path parameters

Parameters are case-sensitive. \* configClass: *string* - The configuration class containing dynamic configuration objects. \* objectType: *string* - The type of configuration object to delete. \* id: *string* - The unique identifier of the object to delete.

### Error Responses

- 403 - Could not delete object
- 404 - {configClass|objectType|id} not found

---

## getInfo

### Since: 12.0.0

### GET /asterisk/info

Gets Asterisk system information.

### Query parameters

- only: *string* - Filter information returned
  - Allowed values: build, system, config, status
  - Allows comma separated values.

---

## ping

### Since: 13.25.0, 16.2.0

### GET /asterisk/ping

Response pong message.

---

## listModules

### Since: 13.5.0

### GET /asterisk/modules

List Asterisk modules.

---

## getModule

### Since: 13.5.0

### GET /asterisk/modules/{moduleName}

Get Asterisk module information.

### Path parameters

Parameters are case-sensitive. \* moduleName: *string* - Module's name

### Error Responses

- 404 - Module could not be found in running modules.
- 409 - Module information could not be retrieved.

---

## loadModule

### Since: 13.5.0

### POST /asterisk/modules/{moduleName}

Load an Asterisk module.

### Path parameters

Parameters are case-sensitive. \* moduleName: *string* - Module's name

### Error Responses

- 409 - Module could not be loaded.

---

## unloadModule

### Since: 13.5.0

### DELETE /asterisk/modules/{moduleName}

Unload an Asterisk module.

### Path parameters

Parameters are case-sensitive. \* moduleName: *string* - Module's name

### Error Responses

- 404 - Module not found in running modules.
- 409 - Module could not be unloaded.

---

## reloadModule

### Since: 13.5.0

### PUT /asterisk/modules/{moduleName}

Reload an Asterisk module.

### Path parameters

Parameters are case-sensitive. \* moduleName: *string* - Module's name

### Error Responses

- 404 - Module not found in running modules.
- 409 - Module could not be reloaded.

---

## listLogChannels

### Since: 13.6.0

### GET /asterisk/logging

Gets Asterisk log channel information.

---

## addLog

### Since: 13.6.0

### POST /asterisk/logging/{logChannelName}

Adds a log channel.

### Path parameters

Parameters are case-sensitive. \* logChannelName: *string* - The log channel to add

### Query parameters

- configuration: *string* - *(required)* levels of the log channel

### Error Responses

- 400 - Bad request body
- 409 - Log channel could not be created.

---

## deleteLog

### Since: 13.6.0

### DELETE /asterisk/logging/{logChannelName}

Deletes a log channel.

### Path parameters

Parameters are case-sensitive. \* logChannelName: *string* - Log channels name

### Error Responses

- 404 - Log channel does not exist.

---

## rotateLog

### Since: 13.6.0

### PUT /asterisk/logging/{logChannelName}/rotate

Rotates a log channel.

### Path parameters

Parameters are case-sensitive. \* logChannelName: *string* - Log channel's name

### Error Responses

- 404 - Log channel does not exist.

---

## getGlobalVar

### Since: 12.0.0

### GET /asterisk/variable

Get the value of a global variable.

### Query parameters

- variable: *string* - *(required)* The variable to get

### Error Responses

- 400 - Missing variable parameter.

---

## setGlobalVar

### Since: 12.0.0

### POST /asterisk/variable

Set the value of a global variable.

### Query parameters

- variable: *string* - *(required)* The variable to set
- value: *string* - The value to set the variable to

### Error Responses

- 400 - Missing variable parameter.
