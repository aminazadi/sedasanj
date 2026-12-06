---
title: Sounds¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Asterisk_REST_Interface/Sounds_REST_API/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Sounds

| Method | Path (Parameters are case-sensitive) | Return Model | Summary | Since |
| --- | --- | --- | --- | --- |
| GET | [/sounds](#list) | [List[Sound]](../Asterisk_REST_Data_Models#sound) | List all sounds. |  |
| GET | [/sounds/{soundId}](#get) | [Sound](../Asterisk_REST_Data_Models#sound) | Get a sound's details. |  |

---

## list

### GET /sounds

List all sounds.

### Query parameters

- lang: *string* - Lookup sound for a specific language.
- format: *string* - Lookup sound in a specific format.

---

## get

### GET /sounds/{soundId}

Get a sound's details.

### Path parameters

Parameters are case-sensitive. \* soundId: *string* - Sound's id
