---
title: Mailboxes¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Asterisk_REST_Interface/Mailboxes_REST_API/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Mailboxes

| Method | Path (Parameters are case-sensitive) | Return Model | Summary | Since |
| --- | --- | --- | --- | --- |
| GET | [/mailboxes](#list) | [List[Mailbox]](../Asterisk_REST_Data_Models#mailbox) | List all mailboxes. |  |
| GET | [/mailboxes/{mailboxName}](#get) | [Mailbox](../Asterisk_REST_Data_Models#mailbox) | Retrieve the current state of a mailbox. |  |
| PUT | [/mailboxes/{mailboxName}](#update) | void | Change the state of a mailbox. (Note - implicitly creates the mailbox). |  |
| DELETE | [/mailboxes/{mailboxName}](#delete) | void | Destroy a mailbox. |  |

---

## list

### GET /mailboxes

List all mailboxes.

---

## get

### GET /mailboxes/{mailboxName}

Retrieve the current state of a mailbox.

### Path parameters

Parameters are case-sensitive. \* mailboxName: *string* - Name of the mailbox

### Error Responses

- 404 - Mailbox not found

---

## update

### PUT /mailboxes/{mailboxName}

Change the state of a mailbox. (Note - implicitly creates the mailbox).

### Path parameters

Parameters are case-sensitive. \* mailboxName: *string* - Name of the mailbox

### Query parameters

- oldMessages: *int* - *(required)* Count of old messages in the mailbox
- newMessages: *int* - *(required)* Count of new messages in the mailbox

### Error Responses

- 404 - Mailbox not found

---

## delete

### DELETE /mailboxes/{mailboxName}

Destroy a mailbox.

### Path parameters

Parameters are case-sensitive. \* mailboxName: *string* - Name of the mailbox

### Error Responses

- 404 - Mailbox not found
