---
title: Asterisk REST Data Models¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Asterisk_REST_Interface/Asterisk_REST_Data_Models/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Asterisk REST Data Models

## AsteriskInfo

### Model

| AsteriskInfo | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 ``` | ``` {   "id": "AsteriskInfo",   "description": "Asterisk system information",   "properties": {     "build": {       "required": false,       "type": "BuildInfo",       "description": "Info about how Asterisk was built"     },     "system": {       "required": false,       "type": "SystemInfo",       "description": "Info about the system running Asterisk"     },     "config": {       "required": false,       "type": "ConfigInfo",       "description": "Info about Asterisk configuration"     },     "status": {       "required": false,       "type": "StatusInfo",       "description": "Info about Asterisk status"     }   } } ``` |

### Properties

- build: [BuildInfo|#BuildInfo] *(optional)* - Info about how Asterisk was built
- config: [ConfigInfo|#ConfigInfo] *(optional)* - Info about Asterisk configuration
- status: [StatusInfo|#StatusInfo] *(optional)* - Info about Asterisk status
- system: [SystemInfo|#SystemInfo] *(optional)* - Info about the system running Asterisk

## AsteriskPing

### Model

| AsteriskPing | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 ``` | ``` {   "id": "AsteriskPing",   "description": "Asterisk ping information",   "properties": {     "asterisk_id": {       "required": true,       "type": "string",       "description": "Asterisk id info"     },     "ping": {       "required": true,       "type": "string",       "description": "Always string value is pong"     },     "timestamp": {       "required": true,       "type": "string",       "description": "The timestamp string of request received time"     }   } } ``` |

### Properties

- asterisk\_id: string - Asterisk id info
- ping: string - Always string value is pong
- timestamp: string - The timestamp string of request received time

## BuildInfo

### Model

| BuildInfo | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 ``` | ``` {   "id": "BuildInfo",   "description": "Info about how Asterisk was built",   "properties": {     "os": {       "required": true,       "type": "string",       "description": "OS Asterisk was built on."     },     "kernel": {       "required": true,       "type": "string",       "description": "Kernel version Asterisk was built on."     },     "options": {       "required": true,       "type": "string",       "description": "Compile time options, or empty string if default."     },     "machine": {       "required": true,       "type": "string",       "description": "Machine architecture (x86_64, i686, ppc, etc.)"     },     "date": {       "required": true,       "type": "string",       "description": "Date and time when Asterisk was built."     },     "user": {       "required": true,       "type": "string",       "description": "Username that build Asterisk"     }   } } ``` |

### Properties

- date: string - Date and time when Asterisk was built.
- kernel: string - Kernel version Asterisk was built on.
- machine: string - Machine architecture (x86\_64, i686, ppc, etc.)
- options: string - Compile time options, or empty string if default.
- os: string - OS Asterisk was built on.
- user: string - Username that build Asterisk

## ConfigInfo

### Model

| ConfigInfo | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 ``` | ``` {   "id": "ConfigInfo",   "description": "Info about Asterisk configuration",   "properties": {     "name": {       "required": true,       "type": "string",       "description": "Asterisk system name."     },     "default_language": {       "required": true,       "type": "string",       "description": "Default language for media playback."     },     "max_channels": {       "required": false,       "type": "int",       "description": "Maximum number of simultaneous channels."     },     "max_open_files": {       "required": false,       "type": "int",       "description": "Maximum number of open file handles (files, sockets)."     },     "max_load": {       "required": false,       "type": "double",       "description": "Maximum load avg on system."     },     "setid": {       "required": true,       "type": "SetId",       "description": "Effective user/group id for running Asterisk."     }   } } ``` |

### Properties

- default\_language: string - Default language for media playback.
- max\_channels: int *(optional)* - Maximum number of simultaneous channels.
- max\_load: double *(optional)* - Maximum load avg on system.
- max\_open\_files: int *(optional)* - Maximum number of open file handles (files, sockets).
- name: string - Asterisk system name.
- setid: [SetId|#SetId] - Effective user/group id for running Asterisk.

## ConfigTuple

### Model

| ConfigTuple | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 ``` | ``` {   "id": "ConfigTuple",   "description": "A key/value pair that makes up part of a configuration object.",   "properties": {     "attribute": {       "required": true,       "type": "string",       "description": "A configuration object attribute."     },     "value": {       "required": true,       "type": "string",       "description": "The value for the attribute."     }   } } ``` |

### Properties

- attribute: string - A configuration object attribute.
- value: string - The value for the attribute.

## LogChannel

### Model

| LogChannel | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 ``` | ``` {   "id": "LogChannel",   "description": "Details of an Asterisk log channel",   "properties": {     "channel": {       "type": "string",       "description": "The log channel path",       "required": true     },     "type": {       "type": "string",       "description": "Types of logs for the log channel",       "required": true     },     "status": {       "type": "string",       "description": "Whether or not a log type is enabled",       "required": true     },     "configuration": {       "type": "string",       "description": "The various log levels",       "required": true     }   } } ``` |

### Properties

- channel: string - The log channel path
- configuration: string - The various log levels
- status: string - Whether or not a log type is enabled
- type: string - Types of logs for the log channel

## Module

### Model

| Module | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 ``` | ``` {   "id": "Module",   "description": "Details of an Asterisk module",   "properties": {     "name": {       "type": "string",       "description": "The name of this module",       "required": true     },     "description": {       "type": "string",       "description": "The description of this module",       "required": true     },     "use_count": {       "type": "int",       "description": "The number of times this module is being used",       "required": true     },     "status": {       "type": "string",       "description": "The running status of this module",       "required": true     },     "support_level": {       "type": "string",       "description": "The support state of this module",       "required": true     }   } } ``` |

### Properties

- description: string - The description of this module
- name: string - The name of this module
- status: string - The running status of this module
- support\_level: string - The support state of this module
- use\_count: int - The number of times this module is being used

## SetId

### Model

| SetId | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 ``` | ``` {   "id": "SetId",   "description": "Effective user/group id",   "properties": {     "user": {       "required": true,       "type": "string",       "description": "Effective user id."     },     "group": {       "required": true,       "type": "string",       "description": "Effective group id."     }   } } ``` |

### Properties

- group: string - Effective group id.
- user: string - Effective user id.

## StatusInfo

### Model

| StatusInfo | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 ``` | ``` {   "id": "StatusInfo",   "description": "Info about Asterisk status",   "properties": {     "startup_time": {       "required": true,       "type": "Date",       "description": "Time when Asterisk was started."     },     "last_reload_time": {       "required": true,       "type": "Date",       "description": "Time when Asterisk was last reloaded."     }   } } ``` |

### Properties

- last\_reload\_time: Date - Time when Asterisk was last reloaded.
- startup\_time: Date - Time when Asterisk was started.

## SystemInfo

### Model

| SystemInfo | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 ``` | ``` {   "id": "SystemInfo",   "description": "Info about Asterisk",   "properties": {     "version": {       "required": true,       "type": "string",       "description": "Asterisk version."     },     "entity_id": {       "required": true,       "type": "string",       "description": ""     }   } } ``` |

### Properties

- entity\_id: string
- version: string - Asterisk version.

## Variable

### Model

| Variable | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 ``` | ``` {   "id": "Variable",   "description": "The value of a channel variable",   "properties": {     "value": {       "required": true,       "type": "string",       "description": "The value of the variable requested"     }   } } ``` |

### Properties

- value: string - The value of the variable requested

## Variables

### Model

| Variables | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 ``` | ``` {   "id": "Variables",   "description": "A dictionary of channel variables",   "properties": {     "variables": {       "required": true,       "type": "object",       "description": "A dictionary of channel variables"     }   } } ``` |

### Properties

- variables: [object|#object] - A dictionary of channel variables

## Endpoint

### Model

| Endpoint | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 ``` | ``` {   "id": "Endpoint",   "description": "An external device that may offer/accept calls to/from Asterisk.\n\nUnlike most resources, which have a single unique identifier, an endpoint is uniquely identified by the technology/resource pair.",   "properties": {     "technology": {       "type": "string",       "description": "Technology of the endpoint",       "required": true     },     "resource": {       "type": "string",       "description": "Identifier of the endpoint, specific to the given technology.",       "required": true     },     "state": {       "type": "string",       "description": "Endpoint's state",       "required": false,       "allowableValues": {         "valueType": "LIST",         "values": [           "unknown",           "offline",           "online"         ]       }     },     "channel_ids": {       "type": "List[string]",       "description": "Id's of channels associated with this endpoint",       "required": true     }   } } ``` |

### Properties

- channel\_ids: List[string] - Id's of channels associated with this endpoint
- resource: string - Identifier of the endpoint, specific to the given technology.
- state: string *(optional)* - Endpoint's state
- technology: string - Technology of the endpoint

## TextMessage

### Model

| TextMessage | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 ``` | ``` {   "id": "TextMessage",   "description": "A text message.",   "properties": {     "from": {       "type": "string",       "description": "A technology specific URI specifying the source of the message. For pjsip technology, any SIP URI can be specified. For xmpp, the URI must correspond to the client connection being used to send the message.",       "required": true     },     "to": {       "type": "string",       "description": "A technology specific URI specifying the destination of the message. Valid technologies include pjsip, and xmp. The destination of a message should be an endpoint.",       "required": true     },     "body": {       "type": "string",       "description": "The text of the message.",       "required": true     },     "variables": {       "type": "object",       "description": "Technology specific key/value pairs (JSON object) associated with the message.",       "required": false     }   } } ``` |

### Properties

- body: string - The text of the message.
- from: string - A technology specific URI specifying the source of the message. For pjsip technology, any SIP URI can be specified. For xmpp, the URI must correspond to the client connection being used to send the message.
- to: string - A technology specific URI specifying the destination of the message. Valid technologies include pjsip, and xmp. The destination of a message should be an endpoint.
- variables: [object|#object] *(optional)* - Technology specific key/value pairs (JSON object) associated with the message.

## CallerID

### Model

| CallerID | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 ``` | ``` {   "id": "CallerID",   "description": "Caller identification",   "properties": {     "name": {       "required": true,       "type": "string"     },     "number": {       "required": true,       "type": "string"     }   } } ``` |

### Properties

- name: string
- number: string

## Channel

### Model

| Channel | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41 42 43 44 45 46 47 48 49 50 51 52 53 54 55 56 57 58 59 60 61 62 63 64 65 66 67 68 69 70 71 72 73 74 75 76 77 78 79 80 81 82 ``` | ``` {   "id": "Channel",   "description": "A specific communication connection between Asterisk and an Endpoint.",   "properties": {     "id": {       "required": true,       "type": "string",       "description": "Unique identifier of the channel.\n\nThis is the same as the Uniqueid field in AMI."     },     "protocol_id": {       "required": true,       "type": "string",       "description": "Protocol id from underlying channel driver (i.e. Call-ID for chan_pjsip; will be empty if not applicable or not implemented by driver)."     },     "name": {       "required": true,       "type": "string",       "description": "Name of the channel (i.e. SIP/foo-0000a7e3)"     },     "state": {       "required": true,       "type": "string",       "allowableValues": {         "valueType": "LIST",         "values": [           "Down",           "Rsrved",           "OffHook",           "Dialing",           "Ring",           "Ringing",           "Up",           "Busy",           "Dialing Offhook",           "Pre-ring",           "Unknown"         ]       }     },     "caller": {       "required": true,       "type": "CallerID"     },     "connected": {       "required": true,       "type": "CallerID"     },     "accountcode": {       "required": true,       "type": "string"     },     "dialplan": {       "required": true,       "type": "DialplanCEP",       "description": "Current location in the dialplan"     },     "creationtime": {       "required": true,       "type": "Date",       "description": "Timestamp when channel was created"     },     "language": {       "required": true,       "type": "string",       "description": "The default spoken language"     },     "channelvars": {       "required": false,       "type": "object",       "description": "Channel variables"     },     "caller_rdnis": {       "type": "string",       "description": "The Caller ID RDNIS"     },     "tenantid": {       "required": false,       "type": "string",       "description": "The Tenant ID for the channel"     }   } } ``` |

### Properties

- accountcode: string
- caller: [CallerID|#CallerID]
- caller\_rdnis: string *(optional)* - The Caller ID RDNIS
- channelvars: [object|#object] *(optional)* - Channel variables
- connected: [CallerID|#CallerID]
- creationtime: Date - Timestamp when channel was created
- dialplan: [DialplanCEP|#DialplanCEP] - Current location in the dialplan
- id: string - Unique identifier of the channel.

This is the same as the Uniqueid field in AMI. \* language: string - The default spoken language \* name: string - Name of the channel (i.e. SIP/foo-0000a7e3) \* protocol\_id: string - Protocol id from underlying channel driver (i.e. Call-ID for chan\_pjsip; will be empty if not applicable or not implemented by driver). \* state: string \* tenantid: string *(optional)* - The Tenant ID for the channel

## Dialed

### Model

| Dialed | |
| --- | --- |
| ``` 1 2 3 4 5 ``` | ``` {   "id": "Dialed",   "description": "Dialed channel information.",   "properties": {} } ``` |

### Properties

## DialplanCEP

### Model

| DialplanCEP | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 ``` | ``` {   "id": "DialplanCEP",   "description": "Dialplan location (context/extension/priority)",   "properties": {     "context": {       "required": true,       "type": "string",       "description": "Context in the dialplan"     },     "exten": {       "required": true,       "type": "string",       "description": "Extension in the dialplan"     },     "priority": {       "required": true,       "type": "long",       "description": "Priority in the dialplan"     },     "app_name": {       "required": true,       "type": "string",       "description": "Name of current dialplan application"     },     "app_data": {       "required": true,       "type": "string",       "description": "Parameter of current dialplan application"     }   } } ``` |

### Properties

- app\_data: string - Parameter of current dialplan application
- app\_name: string - Name of current dialplan application
- context: string - Context in the dialplan
- exten: string - Extension in the dialplan
- priority: long - Priority in the dialplan

## RTPstat

### Model

| RTPstat | |
| --- | --- |
| ```   1   2   3   4   5   6   7   8   9  10  11  12  13  14  15  16  17  18  19  20  21  22  23  24  25  26  27  28  29  30  31  32  33  34  35  36  37  38  39  40  41  42  43  44  45  46  47  48  49  50  51  52  53  54  55  56  57  58  59  60  61  62  63  64  65  66  67  68  69  70  71  72  73  74  75  76  77  78  79  80  81  82  83  84  85  86  87  88  89  90  91  92  93  94  95  96  97  98  99 100 101 102 103 104 105 106 107 108 109 110 111 112 113 114 115 116 117 118 119 120 121 122 123 124 125 126 127 128 129 130 131 132 133 134 135 136 137 138 139 140 141 142 143 144 145 146 147 148 149 150 151 152 153 154 155 156 157 158 159 160 161 162 163 164 165 166 ``` | ``` {   "id": "RTPstat",   "description": "A statistics of a RTP.",   "properties": {     "txcount": {       "required": true,       "type": "int",       "description": "Number of packets transmitted."     },     "rxcount": {       "required": true,       "type": "int",       "description": "Number of packets received."     },     "txjitter": {       "required": false,       "type": "double",       "description": "Jitter on transmitted packets."     },     "rxjitter": {       "required": false,       "type": "double",       "description": "Jitter on received packets."     },     "remote_maxjitter": {       "required": false,       "type": "double",       "description": "Maximum jitter on remote side."     },     "remote_minjitter": {       "required": false,       "type": "double",       "description": "Minimum jitter on remote side."     },     "remote_normdevjitter": {       "required": false,       "type": "double",       "description": "Average jitter on remote side."     },     "remote_stdevjitter": {       "required": false,       "type": "double",       "description": "Standard deviation jitter on remote side."     },     "local_maxjitter": {       "required": false,       "type": "double",       "description": "Maximum jitter on local side."     },     "local_minjitter": {       "required": false,       "type": "double",       "description": "Minimum jitter on local side."     },     "local_normdevjitter": {       "required": false,       "type": "double",       "description": "Average jitter on local side."     },     "local_stdevjitter": {       "required": false,       "type": "double",       "description": "Standard deviation jitter on local side."     },     "txploss": {       "required": true,       "type": "int",       "description": "Number of transmitted packets lost."     },     "rxploss": {       "required": true,       "type": "int",       "description": "Number of received packets lost."     },     "remote_maxrxploss": {       "required": false,       "type": "double",       "description": "Maximum number of packets lost on remote side."     },     "remote_minrxploss": {       "required": false,       "type": "double",       "description": "Minimum number of packets lost on remote side."     },     "remote_normdevrxploss": {       "required": false,       "type": "double",       "description": "Average number of packets lost on remote side."     },     "remote_stdevrxploss": {       "required": false,       "type": "double",       "description": "Standard deviation packets lost on remote side."     },     "local_maxrxploss": {       "required": false,       "type": "double",       "description": "Maximum number of packets lost on local side."     },     "local_minrxploss": {       "required": false,       "type": "double",       "description": "Minimum number of packets lost on local side."     },     "local_normdevrxploss": {       "required": false,       "type": "double",       "description": "Average number of packets lost on local side."     },     "local_stdevrxploss": {       "required": false,       "type": "double",       "description": "Standard deviation packets lost on local side."     },     "rtt": {       "required": false,       "type": "double",       "description": "Total round trip time."     },     "maxrtt": {       "required": false,       "type": "double",       "description": "Maximum round trip time."     },     "minrtt": {       "required": false,       "type": "double",       "description": "Minimum round trip time."     },     "normdevrtt": {       "required": false,       "type": "double",       "description": "Average round trip time."     },     "stdevrtt": {       "required": false,       "type": "double",       "description": "Standard deviation round trip time."     },     "local_ssrc": {       "required": true,       "type": "int",       "description": "Our SSRC."     },     "remote_ssrc": {       "required": true,       "type": "int",       "description": "Their SSRC."     },     "txoctetcount": {       "required": true,       "type": "int",       "description": "Number of octets transmitted."     },     "rxoctetcount": {       "required": true,       "type": "int",       "description": "Number of octets received."     },     "channel_uniqueid": {       "required": true,       "type": "string",       "description": "The Asterisk channel's unique ID that owns this instance."     }   } } ``` |

### Properties

- channel\_uniqueid: string - The Asterisk channel's unique ID that owns this instance.
- local\_maxjitter: double *(optional)* - Maximum jitter on local side.
- local\_maxrxploss: double *(optional)* - Maximum number of packets lost on local side.
- local\_minjitter: double *(optional)* - Minimum jitter on local side.
- local\_minrxploss: double *(optional)* - Minimum number of packets lost on local side.
- local\_normdevjitter: double *(optional)* - Average jitter on local side.
- local\_normdevrxploss: double *(optional)* - Average number of packets lost on local side.
- local\_ssrc: int - Our SSRC.
- local\_stdevjitter: double *(optional)* - Standard deviation jitter on local side.
- local\_stdevrxploss: double *(optional)* - Standard deviation packets lost on local side.
- maxrtt: double *(optional)* - Maximum round trip time.
- minrtt: double *(optional)* - Minimum round trip time.
- normdevrtt: double *(optional)* - Average round trip time.
- remote\_maxjitter: double *(optional)* - Maximum jitter on remote side.
- remote\_maxrxploss: double *(optional)* - Maximum number of packets lost on remote side.
- remote\_minjitter: double *(optional)* - Minimum jitter on remote side.
- remote\_minrxploss: double *(optional)* - Minimum number of packets lost on remote side.
- remote\_normdevjitter: double *(optional)* - Average jitter on remote side.
- remote\_normdevrxploss: double *(optional)* - Average number of packets lost on remote side.
- remote\_ssrc: int - Their SSRC.
- remote\_stdevjitter: double *(optional)* - Standard deviation jitter on remote side.
- remote\_stdevrxploss: double *(optional)* - Standard deviation packets lost on remote side.
- rtt: double *(optional)* - Total round trip time.
- rxcount: int - Number of packets received.
- rxjitter: double *(optional)* - Jitter on received packets.
- rxoctetcount: int - Number of octets received.
- rxploss: int - Number of received packets lost.
- stdevrtt: double *(optional)* - Standard deviation round trip time.
- txcount: int - Number of packets transmitted.
- txjitter: double *(optional)* - Jitter on transmitted packets.
- txoctetcount: int - Number of octets transmitted.
- txploss: int - Number of transmitted packets lost.

## Bridge

### Model

| Bridge | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41 42 43 44 45 46 47 48 49 50 51 52 53 54 55 56 57 58 59 60 61 62 63 64 65 66 67 68 ``` | ``` {   "id": "Bridge",   "description": "The merging of media from one or more channels.\n\nEveryone on the bridge receives the same audio.",   "properties": {     "id": {       "type": "string",       "description": "Unique identifier for this bridge",       "required": true     },     "technology": {       "type": "string",       "description": "Name of the current bridging technology",       "required": true     },     "bridge_type": {       "type": "string",       "description": "Type of bridge technology",       "required": true,       "allowableValues": {         "valueType": "LIST",         "values": [           "mixing",           "holding"         ]       }     },     "bridge_class": {       "type": "string",       "description": "Bridging class",       "required": true     },     "creator": {       "type": "string",       "description": "Entity that created the bridge",       "required": true     },     "name": {       "type": "string",       "description": "Name the creator gave the bridge",       "required": true     },     "channels": {       "type": "List[string]",       "description": "Ids of channels participating in this bridge",       "required": true     },     "video_mode": {       "type": "string",       "description": "The video mode the bridge is using. One of 'none', 'talker', 'sfu', or 'single'.",       "required": false     },     "video_source_id": {       "type": "string",       "description": "The ID of the channel that is the source of video in this bridge, if one exists.",       "required": false     },     "creationtime": {       "required": true,       "type": "Date",       "description": "Timestamp when bridge was created"     },     "bridgevars": {       "required": false,       "type": "object",       "description": "Bridge variables"     }   } } ``` |

### Properties

- bridge\_class: string - Bridging class
- bridge\_type: string - Type of bridge technology
- bridgevars: [object|#object] *(optional)* - Bridge variables
- channels: List[string] - Ids of channels participating in this bridge
- creationtime: Date - Timestamp when bridge was created
- creator: string - Entity that created the bridge
- id: string - Unique identifier for this bridge
- name: string - Name the creator gave the bridge
- technology: string - Name of the current bridging technology
- video\_mode: string *(optional)* - The video mode the bridge is using. One of 'none', 'talker', 'sfu', or 'single'.
- video\_source\_id: string *(optional)* - The ID of the channel that is the source of video in this bridge, if one exists.

## LiveRecording

### Model

| LiveRecording | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41 42 43 44 45 46 47 48 49 50 51 52 53 54 55 56 ``` | ``` {   "id": "LiveRecording",   "description": "A recording that is in progress",   "properties": {     "name": {       "required": true,       "type": "string",       "description": "Base name for the recording"     },     "format": {       "required": true,       "type": "string",       "description": "Recording format (wav, gsm, etc.)"     },     "target_uri": {       "required": true,       "type": "string",       "description": "URI for the channel or bridge being recorded"     },     "state": {       "required": true,       "type": "string",       "allowableValues": {         "valueType": "LIST",         "values": [           "queued",           "recording",           "paused",           "done",           "failed",           "canceled"         ]       }     },     "duration": {       "required": false,       "type": "int",       "description": "Duration in seconds of the recording"     },     "talking_duration": {       "required": false,       "type": "int",       "description": "Duration of talking, in seconds, detected in the recording. This is only available if the recording was initiated with a non-zero maxSilenceSeconds."     },     "silence_duration": {       "required": false,       "type": "int",       "description": "Duration of silence, in seconds, detected in the recording. This is only available if the recording was initiated with a non-zero maxSilenceSeconds."     },     "cause": {       "required": false,       "type": "string",       "description": "Cause for recording failure if failed"     }   } } ``` |

### Properties

- cause: string *(optional)* - Cause for recording failure if failed
- duration: int *(optional)* - Duration in seconds of the recording
- format: string - Recording format (wav, gsm, etc.)
- name: string - Base name for the recording
- silence\_duration: int *(optional)* - Duration of silence, in seconds, detected in the recording. This is only available if the recording was initiated with a non-zero maxSilenceSeconds.
- state: string
- talking\_duration: int *(optional)* - Duration of talking, in seconds, detected in the recording. This is only available if the recording was initiated with a non-zero maxSilenceSeconds.
- target\_uri: string - URI for the channel or bridge being recorded

## StoredRecording

### Model

| StoredRecording | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 ``` | ``` {   "id": "StoredRecording",   "description": "A past recording that may be played back.",   "properties": {     "name": {       "required": true,       "type": "string"     },     "format": {       "required": true,       "type": "string"     }   } } ``` |

### Properties

- format: string
- name: string

## FormatLangPair

### Model

| FormatLangPair | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 ``` | ``` {   "id": "FormatLangPair",   "description": "Identifies the format and language of a sound file",   "properties": {     "language": {       "required": true,       "type": "string"     },     "format": {       "required": true,       "type": "string"     }   } } ``` |

### Properties

- format: string
- language: string

## Sound

### Model

| Sound | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 ``` | ``` {   "id": "Sound",   "description": "A media file that may be played back.",   "properties": {     "id": {       "required": true,       "description": "Sound's identifier.",       "type": "string"     },     "text": {       "required": false,       "description": "Text description of the sound, usually the words spoken.",       "type": "string"     },     "formats": {       "required": true,       "description": "The formats and languages in which this sound is available.",       "type": "List[FormatLangPair]"     }   } } ``` |

### Properties

- formats: [List[FormatLangPair]|#FormatLangPair] - The formats and languages in which this sound is available.
- id: string - Sound's identifier.
- text: string *(optional)* - Text description of the sound, usually the words spoken.

## Playback

### Model

| Playback | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41 42 43 44 45 ``` | ``` {   "id": "Playback",   "description": "Object representing the playback of media to a channel",   "properties": {     "id": {       "type": "string",       "description": "ID for this playback operation",       "required": true     },     "media_uri": {       "type": "string",       "description": "The URI for the media currently being played back.",       "required": true     },     "next_media_uri": {       "type": "string",       "description": "If a list of URIs is being played, the next media URI to be played back.",       "required": false     },     "target_uri": {       "type": "string",       "description": "URI for the channel or bridge to play the media on",       "required": true     },     "language": {       "type": "string",       "description": "For media types that support multiple languages, the language requested for playback."     },     "state": {       "type": "string",       "description": "Current state of the playback operation.",       "required": true,       "allowableValues": {         "valueType": "LIST",         "values": [           "queued",           "playing",           "continuing",           "done",           "failed"         ]       }     }   } } ``` |

### Properties

- id: string - ID for this playback operation
- language: string *(optional)* - For media types that support multiple languages, the language requested for playback.
- media\_uri: string - The URI for the media currently being played back.
- next\_media\_uri: string *(optional)* - If a list of URIs is being played, the next media URI to be played back.
- state: string - Current state of the playback operation.
- target\_uri: string - URI for the channel or bridge to play the media on

## DeviceState

### Model

| DeviceState | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 ``` | ``` {   "id": "DeviceState",   "description": "Represents the state of a device.",   "properties": {     "name": {       "type": "string",       "description": "Name of the device.",       "required": true     },     "state": {       "type": "string",       "description": "Device's state",       "required": true,       "allowableValues": {         "valueType": "LIST",         "values": [           "UNKNOWN",           "NOT_INUSE",           "INUSE",           "BUSY",           "INVALID",           "UNAVAILABLE",           "RINGING",           "RINGINUSE",           "ONHOLD"         ]       }     }   } } ``` |

### Properties

- name: string - Name of the device.
- state: string - Device's state

## Mailbox

### Model

| Mailbox | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 ``` | ``` {   "id": "Mailbox",   "description": "Represents the state of a mailbox.",   "properties": {     "name": {       "type": "string",       "description": "Name of the mailbox.",       "required": true     },     "old_messages": {       "type": "int",       "description": "Count of old messages in the mailbox.",       "required": true     },     "new_messages": {       "type": "int",       "description": "Count of new messages in the mailbox.",       "required": true     }   } } ``` |

### Properties

- name: string - Name of the mailbox.
- new\_messages: int - Count of new messages in the mailbox.
- old\_messages: int - Count of old messages in the mailbox.

## AdditionalParam

### Model

| AdditionalParam | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 ``` | ``` {   "id": "AdditionalParam",   "description": "Protocol specific additional parameter",   "properties": {     "parameter_name": {       "required": true,       "type": "string",       "description": "Name of the parameter"     },     "parameter_value": {       "required": true,       "type": "string",       "description": "Value of the parameter"     }   } } ``` |

### Properties

- parameter\_name: string - Name of the parameter
- parameter\_value: string - Value of the parameter

## ApplicationMoveFailed

Base type: [Event](#event)

### Model

| ApplicationMoveFailed | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 ``` | ``` {   "id": "ApplicationMoveFailed",   "description": "Notification that trying to move a channel to another Stasis application failed.",   "properties": {     "channel": {       "required": true,       "type": "Channel"     },     "destination": {       "required": true,       "type": "string"     },     "args": {       "required": true,       "type": "List[string]",       "description": "Arguments to the application"     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- args: List[string] - Arguments to the application
- channel: [Channel|#Channel]
- destination: string

## ApplicationRegistered

Base type: [Event](#event)

### Model

| ApplicationRegistered | |
| --- | --- |
| ``` 1 2 3 4 5 ``` | ``` {   "id": "ApplicationRegistered",   "description": "Notification that a Stasis app has been registered.",   "properties": {} } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.

## ApplicationReplaced

Base type: [Event](#event)

### Model

| ApplicationReplaced | |
| --- | --- |
| ``` 1 2 3 4 5 ``` | ``` {   "id": "ApplicationReplaced",   "description": "Notification that another WebSocket has taken over for an application.\n\nAn application may only be subscribed to by a single WebSocket at a time. If multiple WebSockets attempt to subscribe to the same application, the newer WebSocket wins, and the older one receives this event.",   "properties": {} } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.

## ApplicationUnregistered

Base type: [Event](#event)

### Model

| ApplicationUnregistered | |
| --- | --- |
| ``` 1 2 3 4 5 ``` | ``` {   "id": "ApplicationUnregistered",   "description": "Notification that a Stasis app has been unregistered.",   "properties": {} } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.

## BridgeAttendedTransfer

Base type: [Event](#event)

### Model

| BridgeAttendedTransfer | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41 42 43 44 45 46 47 48 49 50 51 52 53 54 55 56 57 58 59 60 61 62 63 64 65 66 67 68 69 70 71 72 73 74 75 76 77 78 ``` | ``` {   "id": "BridgeAttendedTransfer",   "description": "Notification that an attended transfer has occurred.",   "properties": {     "transferer_first_leg": {       "description": "First leg of the transferer",       "required": true,       "type": "Channel"     },     "transferer_second_leg": {       "description": "Second leg of the transferer",       "required": true,       "type": "Channel"     },     "replace_channel": {       "description": "The channel that is replacing transferer_first_leg in the swap",       "required": false,       "type": "Channel"     },     "transferee": {       "description": "The channel that is being transferred",       "required": false,       "type": "Channel"     },     "transfer_target": {       "description": "The channel that is being transferred to",       "required": false,       "type": "Channel"     },     "result": {       "description": "The result of the transfer attempt",       "required": true,       "type": "string"     },     "is_external": {       "description": "Whether the transfer was externally initiated or not",       "required": true,       "type": "boolean"     },     "transferer_first_leg_bridge": {       "description": "Bridge the transferer first leg is in",       "type": "Bridge"     },     "transferer_second_leg_bridge": {       "description": "Bridge the transferer second leg is in",       "type": "Bridge"     },     "destination_type": {       "description": "How the transfer was accomplished",       "required": true,       "type": "string"     },     "destination_bridge": {       "description": "Bridge that survived the merge result",       "type": "string"     },     "destination_application": {       "description": "Application that has been transferred into",       "type": "string"     },     "destination_link_first_leg": {       "description": "First leg of a link transfer result",       "type": "Channel"     },     "destination_link_second_leg": {       "description": "Second leg of a link transfer result",       "type": "Channel"     },     "destination_threeway_channel": {       "description": "Transferer channel that survived the threeway result",       "type": "Channel"     },     "destination_threeway_bridge": {       "description": "Bridge that survived the threeway result",       "type": "Bridge"     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- destination\_application: string *(optional)* - Application that has been transferred into
- destination\_bridge: string *(optional)* - Bridge that survived the merge result
- destination\_link\_first\_leg: [Channel|#Channel] *(optional)* - First leg of a link transfer result
- destination\_link\_second\_leg: [Channel|#Channel] *(optional)* - Second leg of a link transfer result
- destination\_threeway\_bridge: [Bridge|#Bridge] *(optional)* - Bridge that survived the threeway result
- destination\_threeway\_channel: [Channel|#Channel] *(optional)* - Transferer channel that survived the threeway result
- destination\_type: string - How the transfer was accomplished
- is\_external: boolean - Whether the transfer was externally initiated or not
- replace\_channel: [Channel|#Channel] *(optional)* - The channel that is replacing transferer\_first\_leg in the swap
- result: string - The result of the transfer attempt
- transfer\_target: [Channel|#Channel] *(optional)* - The channel that is being transferred to
- transferee: [Channel|#Channel] *(optional)* - The channel that is being transferred
- transferer\_first\_leg: [Channel|#Channel] - First leg of the transferer
- transferer\_first\_leg\_bridge: [Bridge|#Bridge] *(optional)* - Bridge the transferer first leg is in
- transferer\_second\_leg: [Channel|#Channel] - Second leg of the transferer
- transferer\_second\_leg\_bridge: [Bridge|#Bridge] *(optional)* - Bridge the transferer second leg is in

## BridgeBlindTransfer

Base type: [Event](#event)

### Model

| BridgeBlindTransfer | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41 42 43 44 45 ``` | ``` {   "id": "BridgeBlindTransfer",   "description": "Notification that a blind transfer has occurred.",   "properties": {     "channel": {       "description": "The channel performing the blind transfer",       "required": true,       "type": "Channel"     },     "replace_channel": {       "description": "The channel that is replacing transferer when the transferee(s) can not be transferred directly",       "required": false,       "type": "Channel"     },     "transferee": {       "description": "The channel that is being transferred",       "required": false,       "type": "Channel"     },     "exten": {       "description": "The extension transferred to",       "required": true,       "type": "string"     },     "context": {       "description": "The context transferred to",       "required": true,       "type": "string"     },     "result": {       "description": "The result of the transfer attempt",       "required": true,       "type": "string"     },     "is_external": {       "description": "Whether the transfer was externally initiated or not",       "required": true,       "type": "boolean"     },     "bridge": {       "description": "The bridge being transferred",       "type": "Bridge"     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- bridge: [Bridge|#Bridge] *(optional)* - The bridge being transferred
- channel: [Channel|#Channel] - The channel performing the blind transfer
- context: string - The context transferred to
- exten: string - The extension transferred to
- is\_external: boolean - Whether the transfer was externally initiated or not
- replace\_channel: [Channel|#Channel] *(optional)* - The channel that is replacing transferer when the transferee(s) can not be transferred directly
- result: string - The result of the transfer attempt
- transferee: [Channel|#Channel] *(optional)* - The channel that is being transferred

## BridgeCreated

Base type: [Event](#event)

### Model

| BridgeCreated | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 ``` | ``` {   "id": "BridgeCreated",   "description": "Notification that a bridge has been created.",   "properties": {     "bridge": {       "required": true,       "type": "Bridge"     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- bridge: [Bridge|#Bridge]

## BridgeDestroyed

Base type: [Event](#event)

### Model

| BridgeDestroyed | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 ``` | ``` {   "id": "BridgeDestroyed",   "description": "Notification that a bridge has been destroyed.",   "properties": {     "bridge": {       "required": true,       "type": "Bridge"     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- bridge: [Bridge|#Bridge]

## BridgeMerged

Base type: [Event](#event)

### Model

| BridgeMerged | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 ``` | ``` {   "id": "BridgeMerged",   "description": "Notification that one bridge has merged into another.",   "properties": {     "bridge": {       "required": true,       "type": "Bridge"     },     "bridge_from": {       "required": true,       "type": "Bridge"     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- bridge: [Bridge|#Bridge]
- bridge\_from: [Bridge|#Bridge]

## BridgeVideoSourceChanged

Base type: [Event](#event)

### Model

| BridgeVideoSourceChanged | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 ``` | ``` {   "id": "BridgeVideoSourceChanged",   "description": "Notification that the source of video in a bridge has changed.",   "properties": {     "bridge": {       "required": true,       "type": "Bridge"     },     "old_video_source_id": {       "required": false,       "type": "string"     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- bridge: [Bridge|#Bridge]
- old\_video\_source\_id: string *(optional)*

## CallBroadcast

Base type: [Event](#event)

### Model

| CallBroadcast | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 ``` | ``` {   "id": "CallBroadcast",   "description": "Notification that a channel is being broadcast to ARI applications for claiming.",   "properties": {     "channel": {       "required": true,       "type": "Channel",       "description": "The channel being broadcast."     },     "caller": {       "required": false,       "type": "string",       "description": "The caller ID number."     },     "called": {       "required": false,       "type": "string",       "description": "The called number."     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- called: string *(optional)* - The called number.
- caller: string *(optional)* - The caller ID number.
- channel: [Channel|#Channel] - The channel being broadcast.

## CallClaimed

Base type: [Event](#event)

### Model

| CallClaimed | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 ``` | ``` {   "id": "CallClaimed",   "description": "Notification that a broadcast channel has been successfully claimed by an ARI application.",   "properties": {     "channel": {       "required": true,       "type": "Channel",       "description": "The channel that was claimed."     },     "winner_app": {       "required": true,       "type": "string",       "description": "The name of the ARI application that claimed the channel."     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- channel: [Channel|#Channel] - The channel that was claimed.
- winner\_app: string - The name of the ARI application that claimed the channel.

## ChannelCallerId

Base type: [Event](#event)

### Model

| ChannelCallerId | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 ``` | ``` {   "id": "ChannelCallerId",   "description": "Channel changed Caller ID.",   "properties": {     "caller_presentation": {       "required": true,       "type": "int",       "description": "The integer representation of the Caller Presentation value."     },     "caller_presentation_txt": {       "required": true,       "type": "string",       "description": "The text representation of the Caller Presentation value."     },     "channel": {       "required": true,       "type": "Channel",       "description": "The channel that changed Caller ID."     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- caller\_presentation: int - The integer representation of the Caller Presentation value.
- caller\_presentation\_txt: string - The text representation of the Caller Presentation value.
- channel: [Channel|#Channel] - The channel that changed Caller ID.

## ChannelConnectedLine

Base type: [Event](#event)

### Model

| ChannelConnectedLine | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 ``` | ``` {   "id": "ChannelConnectedLine",   "description": "Channel changed Connected Line.",   "properties": {     "channel": {       "required": true,       "type": "Channel",       "description": "The channel whose connected line has changed."     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- channel: [Channel|#Channel] - The channel whose connected line has changed.

## ChannelCreated

Base type: [Event](#event)

### Model

| ChannelCreated | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 ``` | ``` {   "id": "ChannelCreated",   "description": "Notification that a channel has been created.",   "properties": {     "channel": {       "required": true,       "type": "Channel"     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- channel: [Channel|#Channel]

## ChannelDestroyed

Base type: [Event](#event)

### Model

| ChannelDestroyed | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 ``` | ``` {   "id": "ChannelDestroyed",   "description": "Notification that a channel has been destroyed.",   "properties": {     "cause": {       "required": true,       "description": "Integer representation of the cause of the hangup",       "type": "int"     },     "cause_txt": {       "required": true,       "description": "Text representation of the cause of the hangup",       "type": "string"     },     "tech_cause": {       "type": "int",       "description": "Integer representation of the technology-specific off-nominal cause of the hangup."     },     "channel": {       "required": true,       "type": "Channel"     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- cause: int - Integer representation of the cause of the hangup
- cause\_txt: string - Text representation of the cause of the hangup
- channel: [Channel|#Channel]
- tech\_cause: int *(optional)* - Integer representation of the technology-specific off-nominal cause of the hangup.

## ChannelDialplan

Base type: [Event](#event)

### Model

| ChannelDialplan | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 ``` | ``` {   "id": "ChannelDialplan",   "description": "Channel changed location in the dialplan.",   "properties": {     "channel": {       "required": true,       "type": "Channel",       "description": "The channel that changed dialplan location."     },     "dialplan_app": {       "required": true,       "type": "string",       "description": "The application about to be executed."     },     "dialplan_app_data": {       "required": true,       "type": "string",       "description": "The data to be passed to the application."     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- channel: [Channel|#Channel] - The channel that changed dialplan location.
- dialplan\_app: string - The application about to be executed.
- dialplan\_app\_data: string - The data to be passed to the application.

## ChannelDtmfReceived

Base type: [Event](#event)

### Model

| ChannelDtmfReceived | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 ``` | ``` {   "id": "ChannelDtmfReceived",   "description": "DTMF received on a channel.\n\nThis event is sent when the DTMF ends. There is no notification about the start of DTMF",   "properties": {     "digit": {       "required": true,       "type": "string",       "description": "DTMF digit received (0-9, A-E, # or *)"     },     "duration_ms": {       "required": true,       "type": "int",       "description": "Number of milliseconds DTMF was received"     },     "channel": {       "required": true,       "type": "Channel",       "description": "The channel on which DTMF was received"     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- channel: [Channel|#Channel] - The channel on which DTMF was received
- digit: string - DTMF digit received (0-9, A-E, # or \*)
- duration\_ms: int - Number of milliseconds DTMF was received

## ChannelEnteredBridge

Base type: [Event](#event)

### Model

| ChannelEnteredBridge | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 ``` | ``` {   "id": "ChannelEnteredBridge",   "description": "Notification that a channel has entered a bridge.",   "properties": {     "bridge": {       "required": true,       "type": "Bridge"     },     "channel": {       "type": "Channel"     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- bridge: [Bridge|#Bridge]
- channel: [Channel|#Channel] *(optional)*

## ChannelHangupRequest

Base type: [Event](#event)

### Model

| ChannelHangupRequest | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 ``` | ``` {   "id": "ChannelHangupRequest",   "description": "A hangup was requested on the channel.",   "properties": {     "cause": {       "type": "int",       "description": "Integer representation of the cause of the hangup."     },     "tech_cause": {       "type": "int",       "description": "Integer representation of the technology-specific off-nominal cause of the hangup."     },     "soft": {       "type": "boolean",       "description": "Whether the hangup request was a soft hangup request."     },     "channel": {       "required": true,       "type": "Channel",       "description": "The channel on which the hangup was requested."     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- cause: int *(optional)* - Integer representation of the cause of the hangup.
- channel: [Channel|#Channel] - The channel on which the hangup was requested.
- soft: boolean *(optional)* - Whether the hangup request was a soft hangup request.
- tech\_cause: int *(optional)* - Integer representation of the technology-specific off-nominal cause of the hangup.

## ChannelHold

Base type: [Event](#event)

### Model

| ChannelHold | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 ``` | ``` {   "id": "ChannelHold",   "description": "A channel initiated a media hold.",   "properties": {     "channel": {       "required": true,       "type": "Channel",       "description": "The channel that initiated the hold event."     },     "musicclass": {       "required": false,       "type": "string",       "description": "The music on hold class that the initiator requested."     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- channel: [Channel|#Channel] - The channel that initiated the hold event.
- musicclass: string *(optional)* - The music on hold class that the initiator requested.

## ChannelLeftBridge

Base type: [Event](#event)

### Model

| ChannelLeftBridge | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 ``` | ``` {   "id": "ChannelLeftBridge",   "description": "Notification that a channel has left a bridge.",   "properties": {     "bridge": {       "required": true,       "type": "Bridge"     },     "channel": {       "required": true,       "type": "Channel"     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- bridge: [Bridge|#Bridge]
- channel: [Channel|#Channel]

## ChannelStateChange

Base type: [Event](#event)

### Model

| ChannelStateChange | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 ``` | ``` {   "id": "ChannelStateChange",   "description": "Notification of a channel's state change.",   "properties": {     "channel": {       "required": true,       "type": "Channel"     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- channel: [Channel|#Channel]

## ChannelTalkingFinished

Base type: [Event](#event)

### Model

| ChannelTalkingFinished | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 ``` | ``` {   "id": "ChannelTalkingFinished",   "description": "Talking is no longer detected on the channel.",   "properties": {     "channel": {       "required": true,       "type": "Channel",       "description": "The channel on which talking completed."     },     "duration": {       "required": true,       "type": "int",       "description": "The length of time, in milliseconds, that talking was detected on the channel"     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- channel: [Channel|#Channel] - The channel on which talking completed.
- duration: int - The length of time, in milliseconds, that talking was detected on the channel

## ChannelTalkingStarted

Base type: [Event](#event)

### Model

| ChannelTalkingStarted | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 ``` | ``` {   "id": "ChannelTalkingStarted",   "description": "Talking was detected on the channel.",   "properties": {     "channel": {       "required": true,       "type": "Channel",       "description": "The channel on which talking started."     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- channel: [Channel|#Channel] - The channel on which talking started.

## ChannelToneDetected

Base type: [Event](#event)

### Model

| ChannelToneDetected | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 ``` | ``` {   "id": "ChannelToneDetected",   "description": "Tone was detected on the channel.",   "properties": {     "channel": {       "required": true,       "type": "Channel",       "description": "The channel the tone was detected on."     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- channel: [Channel|#Channel] - The channel the tone was detected on.

## ChannelTransfer

Base type: [Event](#event)

### Model

| ChannelTransfer | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 ``` | ``` {   "id": "ChannelTransfer",   "description": "transfer on a channel.",   "properties": {     "state": {       "required": false,       "type": "string",       "description": "Transfer State"     },     "refer_to": {       "required": true,       "type": "ReferTo",       "description": "Refer-To information with optionally both affected channels"     },     "referred_by": {       "required": true,       "type": "ReferredBy",       "description": "Referred-By SIP Header according rfc3892"     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- refer\_to: [ReferTo|#ReferTo] - Refer-To information with optionally both affected channels
- referred\_by: [ReferredBy|#ReferredBy] - Referred-By SIP Header according rfc3892
- state: string *(optional)* - Transfer State

## ChannelUnhold

Base type: [Event](#event)

### Model

| ChannelUnhold | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 ``` | ``` {   "id": "ChannelUnhold",   "description": "A channel initiated a media unhold.",   "properties": {     "channel": {       "required": true,       "type": "Channel",       "description": "The channel that initiated the unhold event."     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- channel: [Channel|#Channel] - The channel that initiated the unhold event.

## ChannelUserevent

Base type: [Event](#event)

### Model

| ChannelUserevent | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 ``` | ``` {   "id": "ChannelUserevent",   "description": "User-generated event with additional user-defined fields in the object.",   "properties": {     "eventname": {       "required": true,       "type": "string",       "description": "The name of the user event."     },     "channel": {       "required": false,       "type": "Channel",       "description": "A channel that is signaled with the user event."     },     "bridge": {       "required": false,       "type": "Bridge",       "description": "A bridge that is signaled with the user event."     },     "endpoint": {       "required": false,       "type": "Endpoint",       "description": "A endpoint that is signaled with the user event."     },     "userevent": {       "required": true,       "type": "object",       "description": "Custom Userevent data"     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- bridge: [Bridge|#Bridge] *(optional)* - A bridge that is signaled with the user event.
- channel: [Channel|#Channel] *(optional)* - A channel that is signaled with the user event.
- endpoint: [Endpoint|#Endpoint] *(optional)* - A endpoint that is signaled with the user event.
- eventname: string - The name of the user event.
- userevent: [object|#object] - Custom Userevent data

## ChannelVarset

Base type: [Event](#event)

### Model

| ChannelVarset | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 ``` | ``` {   "id": "ChannelVarset",   "description": "Channel variable changed.",   "properties": {     "variable": {       "required": true,       "type": "string",       "description": "The variable that changed."     },     "value": {       "required": true,       "type": "string",       "description": "The new value of the variable."     },     "channel": {       "required": false,       "type": "Channel",       "description": "The channel on which the variable was set.\n\nIf missing, the variable is a global variable."     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- channel: [Channel|#Channel] *(optional)* - The channel on which the variable was set.

If missing, the variable is a global variable. \* value: string - The new value of the variable. \* variable: string - The variable that changed.

## ContactInfo

### Model

| ContactInfo | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 ``` | ``` {   "id": "ContactInfo",   "description": "Detailed information about a contact on an endpoint.",   "properties": {     "uri": {       "type": "string",       "description": "The location of the contact.",       "required": true     },     "contact_status": {       "type": "string",       "description": "The current status of the contact.",       "required": true,       "allowableValues": {         "valueType": "LIST",         "values": [           "Unreachable",           "Reachable",           "Unknown",           "NonQualified",           "Removed"         ]       }     },     "aor": {       "type": "string",       "description": "The Address of Record this contact belongs to.",       "required": true     },     "roundtrip_usec": {       "type": "string",       "description": "Current round trip time, in microseconds, for the contact.",       "required": false     }   } } ``` |

### Properties

- aor: string - The Address of Record this contact belongs to.
- contact\_status: string - The current status of the contact.
- roundtrip\_usec: string *(optional)* - Current round trip time, in microseconds, for the contact.
- uri: string - The location of the contact.

## ContactStatusChange

Base type: [Event](#event)

### Model

| ContactStatusChange | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 ``` | ``` {   "id": "ContactStatusChange",   "description": "The state of a contact on an endpoint has changed.",   "properties": {     "endpoint": {       "required": true,       "type": "Endpoint"     },     "contact_info": {       "required": true,       "type": "ContactInfo"     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- contact\_info: [ContactInfo|#ContactInfo]
- endpoint: [Endpoint|#Endpoint]

## DeviceStateChanged

Base type: [Event](#event)

### Model

| DeviceStateChanged | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 ``` | ``` {   "id": "DeviceStateChanged",   "description": "Notification that a device state has changed.",   "properties": {     "device_state": {       "type": "DeviceState",       "description": "Device state object",       "required": true     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- device\_state: [DeviceState|#DeviceState] - Device state object

## Dial

Base type: [Event](#event)

### Model

| Dial | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 ``` | ``` {   "id": "Dial",   "description": "Dialing state has changed.",   "properties": {     "caller": {       "required": false,       "type": "Channel",       "description": "The calling channel."     },     "peer": {       "required": true,       "type": "Channel",       "description": "The dialed channel."     },     "forward": {       "required": false,       "type": "string",       "description": "Forwarding target requested by the original dialed channel."     },     "forwarded": {       "required": false,       "type": "Channel",       "description": "Channel that the caller has been forwarded to."     },     "dialstring": {       "required": false,       "type": "string",       "description": "The dial string for calling the peer channel."     },     "dialstatus": {       "required": true,       "type": "string",       "description": "Current status of the dialing attempt to the peer."     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- caller: [Channel|#Channel] *(optional)* - The calling channel.
- dialstatus: string - Current status of the dialing attempt to the peer.
- dialstring: string *(optional)* - The dial string for calling the peer channel.
- forward: string *(optional)* - Forwarding target requested by the original dialed channel.
- forwarded: [Channel|#Channel] *(optional)* - Channel that the caller has been forwarded to.
- peer: [Channel|#Channel] - The dialed channel.

## EndpointStateChange

Base type: [Event](#event)

### Model

| EndpointStateChange | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 ``` | ``` {   "id": "EndpointStateChange",   "description": "Endpoint state changed.",   "properties": {     "endpoint": {       "required": true,       "type": "Endpoint"     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- endpoint: [Endpoint|#Endpoint]

## Event

Base type: [Message](#message) Subtypes: [ApplicationMoveFailed](#applicationmovefailed) [ApplicationRegistered](#applicationregistered) [ApplicationReplaced](#applicationreplaced) [ApplicationUnregistered](#applicationunregistered) [BridgeAttendedTransfer](#bridgeattendedtransfer) [BridgeBlindTransfer](#bridgeblindtransfer) [BridgeCreated](#bridgecreated) [BridgeDestroyed](#bridgedestroyed) [BridgeMerged](#bridgemerged) [BridgeVideoSourceChanged](#bridgevideosourcechanged) [CallBroadcast](#callbroadcast) [CallClaimed](#callclaimed) [ChannelCallerId](#channelcallerid) [ChannelConnectedLine](#channelconnectedline) [ChannelCreated](#channelcreated) [ChannelDestroyed](#channeldestroyed) [ChannelDialplan](#channeldialplan) [ChannelDtmfReceived](#channeldtmfreceived) [ChannelEnteredBridge](#channelenteredbridge) [ChannelHangupRequest](#channelhanguprequest) [ChannelHold](#channelhold) [ChannelLeftBridge](#channelleftbridge) [ChannelStateChange](#channelstatechange) [ChannelTalkingFinished](#channeltalkingfinished) [ChannelTalkingStarted](#channeltalkingstarted) [ChannelToneDetected](#channeltonedetected) [ChannelTransfer](#channeltransfer) [ChannelUnhold](#channelunhold) [ChannelUserevent](#channeluserevent) [ChannelVarset](#channelvarset) [ContactStatusChange](#contactstatuschange) [DeviceStateChanged](#devicestatechanged) [Dial](#dial) [EndpointStateChange](#endpointstatechange) [PeerStatusChange](#peerstatuschange) [PlaybackContinuing](#playbackcontinuing) [PlaybackFinished](#playbackfinished) [PlaybackStarted](#playbackstarted) [RESTResponse](#restresponse) [RecordingFailed](#recordingfailed) [RecordingFinished](#recordingfinished) [RecordingStarted](#recordingstarted) [StasisEnd](#stasisend) [StasisStart](#stasisstart) [TextMessageReceived](#textmessagereceived)

### Model

| Event | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41 42 43 44 45 46 47 48 49 50 51 52 53 54 55 56 57 58 59 60 61 62 63 ``` | ``` {   "id": "Event",   "description": "Base type for asynchronous events from Asterisk.",   "properties": {     "application": {       "type": "string",       "description": "Name of the application receiving the event.",       "required": true     },     "timestamp": {       "type": "Date",       "description": "Time at which this event was created.",       "required": true     }   },   "subTypes": [     "DeviceStateChanged",     "PlaybackStarted",     "PlaybackContinuing",     "PlaybackFinished",     "RecordingStarted",     "RecordingFinished",     "RecordingFailed",     "ApplicationMoveFailed",     "ApplicationRegistered",     "ApplicationUnregistered",     "ApplicationReplaced",     "BridgeCreated",     "BridgeDestroyed",     "BridgeMerged",     "BridgeBlindTransfer",     "BridgeAttendedTransfer",     "BridgeVideoSourceChanged",     "ChannelCreated",     "ChannelDestroyed",     "ChannelEnteredBridge",     "ChannelLeftBridge",     "ChannelStateChange",     "ChannelDtmfReceived",     "ChannelDialplan",     "ChannelCallerId",     "ChannelUserevent",     "ChannelHangupRequest",     "ChannelVarset",     "ChannelToneDetected",     "ChannelTalkingStarted",     "ChannelTalkingFinished",     "ChannelHold",     "ChannelUnhold",     "ContactStatusChange",     "EndpointStateChange",     "Dial",     "StasisEnd",     "StasisStart",     "TextMessageReceived",     "ChannelConnectedLine",     "PeerStatusChange",     "ChannelTransfer",     "RESTResponse",     "CallBroadcast",     "CallClaimed"   ] } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.

## Message

Subtypes: [ApplicationMoveFailed](#applicationmovefailed) [ApplicationRegistered](#applicationregistered) [ApplicationReplaced](#applicationreplaced) [ApplicationUnregistered](#applicationunregistered) [BridgeAttendedTransfer](#bridgeattendedtransfer) [BridgeBlindTransfer](#bridgeblindtransfer) [BridgeCreated](#bridgecreated) [BridgeDestroyed](#bridgedestroyed) [BridgeMerged](#bridgemerged) [BridgeVideoSourceChanged](#bridgevideosourcechanged) [CallBroadcast](#callbroadcast) [CallClaimed](#callclaimed) [ChannelCallerId](#channelcallerid) [ChannelConnectedLine](#channelconnectedline) [ChannelCreated](#channelcreated) [ChannelDestroyed](#channeldestroyed) [ChannelDialplan](#channeldialplan) [ChannelDtmfReceived](#channeldtmfreceived) [ChannelEnteredBridge](#channelenteredbridge) [ChannelHangupRequest](#channelhanguprequest) [ChannelHold](#channelhold) [ChannelLeftBridge](#channelleftbridge) [ChannelStateChange](#channelstatechange) [ChannelTalkingFinished](#channeltalkingfinished) [ChannelTalkingStarted](#channeltalkingstarted) [ChannelToneDetected](#channeltonedetected) [ChannelTransfer](#channeltransfer) [ChannelUnhold](#channelunhold) [ChannelUserevent](#channeluserevent) [ChannelVarset](#channelvarset) [ContactStatusChange](#contactstatuschange) [DeviceStateChanged](#devicestatechanged) [Dial](#dial) [EndpointStateChange](#endpointstatechange) [Event](#event) [MissingParams](#missingparams) [PeerStatusChange](#peerstatuschange) [PlaybackContinuing](#playbackcontinuing) [PlaybackFinished](#playbackfinished) [PlaybackStarted](#playbackstarted) [RESTResponse](#restresponse) [RecordingFailed](#recordingfailed) [RecordingFinished](#recordingfinished) [RecordingStarted](#recordingstarted) [StasisEnd](#stasisend) [StasisStart](#stasisstart) [TextMessageReceived](#textmessagereceived)

### Model

| Message | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 ``` | ``` {   "id": "Message",   "description": "Base type for errors and events",   "discriminator": "type",   "properties": {     "type": {       "type": "string",       "required": true,       "description": "Indicates the type of this message."     },     "asterisk_id": {       "type": "string",       "required": false,       "description": "The unique ID for the Asterisk instance that raised this event."     }   },   "subTypes": [     "MissingParams",     "Event"   ] } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.

## MissingParams

Base type: [Message](#message)

### Model

| MissingParams | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 ``` | ``` {   "id": "MissingParams",   "description": "Error event sent when required params are missing.",   "properties": {     "params": {       "required": true,       "type": "List[string]",       "description": "A list of the missing parameters"     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- params: List[string] - A list of the missing parameters

## Peer

### Model

| Peer | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 ``` | ``` {   "id": "Peer",   "description": "Detailed information about a remote peer that communicates with Asterisk.",   "properties": {     "peer_status": {       "type": "string",       "description": "The current state of the peer. Note that the values of the status are dependent on the underlying peer technology.",       "required": true     },     "cause": {       "type": "string",       "description": "An optional reason associated with the change in peer_status.",       "required": false     },     "address": {       "type": "string",       "description": "The IP address of the peer.",       "required": false     },     "port": {       "type": "string",       "description": "The port of the peer.",       "required": false     },     "time": {       "type": "string",       "description": "The last known time the peer was contacted.",       "required": false     }   } } ``` |

### Properties

- address: string *(optional)* - The IP address of the peer.
- cause: string *(optional)* - An optional reason associated with the change in peer\_status.
- peer\_status: string - The current state of the peer. Note that the values of the status are dependent on the underlying peer technology.
- port: string *(optional)* - The port of the peer.
- time: string *(optional)* - The last known time the peer was contacted.

## PeerStatusChange

Base type: [Event](#event)

### Model

| PeerStatusChange | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 ``` | ``` {   "id": "PeerStatusChange",   "description": "The state of a peer associated with an endpoint has changed.",   "properties": {     "endpoint": {       "required": true,       "type": "Endpoint"     },     "peer": {       "required": true,       "type": "Peer"     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- endpoint: [Endpoint|#Endpoint]
- peer: [Peer|#Peer]

## PlaybackContinuing

Base type: [Event](#event)

### Model

| PlaybackContinuing | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 ``` | ``` {   "id": "PlaybackContinuing",   "description": "Event showing the continuation of a media playback operation from one media URI to the next in the list.",   "properties": {     "playback": {       "type": "Playback",       "description": "Playback control object",       "required": true     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- playback: [Playback|#Playback] - Playback control object

## PlaybackFinished

Base type: [Event](#event)

### Model

| PlaybackFinished | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 ``` | ``` {   "id": "PlaybackFinished",   "description": "Event showing the completion of a media playback operation.",   "properties": {     "playback": {       "type": "Playback",       "description": "Playback control object",       "required": true     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- playback: [Playback|#Playback] - Playback control object

## PlaybackStarted

Base type: [Event](#event)

### Model

| PlaybackStarted | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 ``` | ``` {   "id": "PlaybackStarted",   "description": "Event showing the start of a media playback operation.",   "properties": {     "playback": {       "type": "Playback",       "description": "Playback control object",       "required": true     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- playback: [Playback|#Playback] - Playback control object

## RESTHeader

### Model

| RESTHeader | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 ``` | ``` {   "id": "RESTHeader",   "description": "REST over Websocket header",   "properties": {     "name": {       "type": "string",       "description": "Header name",       "required": true     },     "value": {       "required": true,       "type": "string",       "description": "Header value"     }   } } ``` |

### Properties

- name: string - Header name
- value: string - Header value

## RESTQueryStringParameter

### Model

| RESTQueryStringParameter | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 ``` | ``` {   "id": "RESTQueryStringParameter",   "description": "REST over Websocket Query String Parameter",   "properties": {     "name": {       "type": "string",       "description": "Parameter name",       "required": true     },     "value": {       "required": true,       "type": "string",       "description": "Parameter value"     }   } } ``` |

### Properties

- name: string - Parameter name
- value: string - Parameter value

## RESTRequest

### Model

| RESTRequest | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41 42 43 44 45 46 ``` | ``` {   "id": "RESTRequest",   "description": "REST over Websocket Request.",   "properties": {     "type": {       "type": "string",       "description": "Message type.  Must be 'RESTRequest'",       "required": true     },     "transaction_id": {       "type": "string",       "description": "Opaque transaction id.  Can be any valid string.  Will be returned in any response to this request.",       "required": true     },     "request_id": {       "type": "string",       "description": "Opaque request id.  Can be any valid string.  Will be returned in any response to this request.",       "required": true     },     "method": {       "required": true,       "type": "string",       "description": "HTTP method (GET, PUT, POST, DELETE, etc.)"     },     "uri": {       "required": true,       "type": "string",       "description": "Resource URI with optional query string parameters."     },     "content_type": {       "required": false,       "type": "string",       "description": "The Content-Type of the message body."     },     "query_strings": {       "required": false,       "type": "List[RESTQueryStringParameter]",       "description": "Request query string parameters."     },     "message_body": {       "required": false,       "type": "string",       "description": "Request message body. Only content types application/json and application/x-www-form-urlencoded are supported."     }   } } ``` |

### Properties

- content\_type: string *(optional)* - The Content-Type of the message body.
- message\_body: string *(optional)* - Request message body. Only content types application/json and application/x-www-form-urlencoded are supported.
- method: string - HTTP method (GET, PUT, POST, DELETE, etc.)
- query\_strings: [List[RESTQueryStringParameter]|#RESTQueryStringParameter] *(optional)* - Request query string parameters.
- request\_id: string - Opaque request id. Can be any valid string. Will be returned in any response to this request.
- transaction\_id: string - Opaque transaction id. Can be any valid string. Will be returned in any response to this request.
- type: string - Message type. Must be 'RESTRequest'
- uri: string - Resource URI with optional query string parameters.

## RESTResponse

Base type: [Event](#event)

### Model

| RESTResponse | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41 ``` | ``` {   "id": "RESTResponse",   "description": "REST over Websocket Response.",   "properties": {     "transaction_id": {       "type": "string",       "description": "Opaque transaction id.  Will be whatever was specified on the original request.",       "required": true     },     "request_id": {       "type": "string",       "description": "Opaque request id.  Will be whatever was specified on the original request.",       "required": true     },     "status_code": {       "required": true,       "type": "int",       "description": "HTTP status code"     },     "reason_phrase": {       "required": true,       "type": "string",       "description": "HTTP reason phrase"     },     "uri": {       "required": true,       "type": "string",       "description": "Original request resource URI"     },     "content_type": {       "required": false,       "type": "string",       "description": "The Content-Type of the message body."     },     "message_body": {       "required": false,       "type": "string",       "description": "Response message body"     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- content\_type: string *(optional)* - The Content-Type of the message body.
- message\_body: string *(optional)* - Response message body
- reason\_phrase: string - HTTP reason phrase
- request\_id: string - Opaque request id. Will be whatever was specified on the original request.
- status\_code: int - HTTP status code
- transaction\_id: string - Opaque transaction id. Will be whatever was specified on the original request.
- uri: string - Original request resource URI

## RecordingFailed

Base type: [Event](#event)

### Model

| RecordingFailed | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 ``` | ``` {   "id": "RecordingFailed",   "description": "Event showing failure of a recording operation.",   "properties": {     "recording": {       "type": "LiveRecording",       "description": "Recording control object",       "required": true     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- recording: [LiveRecording|#LiveRecording] - Recording control object

## RecordingFinished

Base type: [Event](#event)

### Model

| RecordingFinished | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 ``` | ``` {   "id": "RecordingFinished",   "description": "Event showing the completion of a recording operation.",   "properties": {     "recording": {       "type": "LiveRecording",       "description": "Recording control object",       "required": true     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- recording: [LiveRecording|#LiveRecording] - Recording control object

## RecordingStarted

Base type: [Event](#event)

### Model

| RecordingStarted | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 ``` | ``` {   "id": "RecordingStarted",   "description": "Event showing the start of a recording operation.",   "properties": {     "recording": {       "type": "LiveRecording",       "description": "Recording control object",       "required": true     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- recording: [LiveRecording|#LiveRecording] - Recording control object

## ReferTo

### Model

| ReferTo | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 ``` | ``` {   "id": "ReferTo",   "description": "transfer destination requested by transferee",   "properties": {     "requested_destination": {       "required": true,       "type": "RequiredDestination"     },     "destination_channel": {       "required": false,       "type": "Channel",       "description": "The Channel Object, that is to be replaced"     },     "connected_channel": {       "required": false,       "type": "Channel",       "description": "Channel, connected to the to be replaced channel"     },     "bridge": {       "required": false,       "type": "Bridge",       "description": "Bridge connecting both destination channels"     }   } } ``` |

### Properties

- bridge: [Bridge|#Bridge] *(optional)* - Bridge connecting both destination channels
- connected\_channel: [Channel|#Channel] *(optional)* - Channel, connected to the to be replaced channel
- destination\_channel: [Channel|#Channel] *(optional)* - The Channel Object, that is to be replaced
- requested\_destination: [RequiredDestination|#RequiredDestination]

## ReferredBy

### Model

| ReferredBy | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 ``` | ``` {   "id": "ReferredBy",   "description": "transfer destination requested by transferee",   "properties": {     "source_channel": {       "required": true,       "type": "Channel",       "description": "The channel on which the refer was received"     },     "connected_channel": {       "required": false,       "type": "Channel",       "description": "Channel, Connected to the channel, receiving the transfer request on."     },     "bridge": {       "required": false,       "type": "Bridge",       "description": "Bridge connecting both Channels"     }   } } ``` |

### Properties

- bridge: [Bridge|#Bridge] *(optional)* - Bridge connecting both Channels
- connected\_channel: [Channel|#Channel] *(optional)* - Channel, Connected to the channel, receiving the transfer request on.
- source\_channel: [Channel|#Channel] - The channel on which the refer was received

## RequiredDestination

### Model

| RequiredDestination | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 ``` | ``` {   "id": "RequiredDestination",   "description": "Information about the requested destination",   "properties": {     "protocol_id": {       "required": false,       "type": "string",       "description": "the requested protocol-id by the referee in case of SIP channel, this is a SIP Call ID, Mutually exclusive to destination"     },     "destination": {       "required": false,       "type": "string",       "description": "Destination User Part. Only for Blind transfer. Mutually exclusive to protocol_id"     },     "additional_protocol_params": {       "required": false,       "type": "List[AdditionalParam]",       "description": "List of additional protocol specific information"     }   } } ``` |

### Properties

- additional\_protocol\_params: [List[AdditionalParam]|#AdditionalParam] *(optional)* - List of additional protocol specific information
- destination: string *(optional)* - Destination User Part. Only for Blind transfer. Mutually exclusive to protocol\_id
- protocol\_id: string *(optional)* - the requested protocol-id by the referee in case of SIP channel, this is a SIP Call ID, Mutually exclusive to destination

## StasisEnd

Base type: [Event](#event)

### Model

| StasisEnd | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 ``` | ``` {   "id": "StasisEnd",   "description": "Notification that a channel has left a Stasis application.",   "properties": {     "channel": {       "required": true,       "type": "Channel"     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- channel: [Channel|#Channel]

## StasisStart

Base type: [Event](#event)

### Model

| StasisStart | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 ``` | ``` {   "id": "StasisStart",   "description": "Notification that a channel has entered a Stasis application.",   "properties": {     "args": {       "required": true,       "type": "List[string]",       "description": "Arguments to the application"     },     "channel": {       "required": true,       "type": "Channel"     },     "replace_channel": {       "required": false,       "type": "Channel"     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- args: List[string] - Arguments to the application
- channel: [Channel|#Channel]
- replace\_channel: [Channel|#Channel] *(optional)*

## TextMessageReceived

Base type: [Event](#event)

### Model

| TextMessageReceived | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 ``` | ``` {   "id": "TextMessageReceived",   "description": "A text message was received from an endpoint.",   "properties": {     "message": {       "required": true,       "type": "TextMessage"     },     "endpoint": {       "required": false,       "type": "Endpoint"     }   } } ``` |

### Properties

- asterisk\_id: string *(optional)* - The unique ID for the Asterisk instance that raised this event.
- type: string - Indicates the type of this message.
- application: string - Name of the application receiving the event.
- timestamp: Date - Time at which this event was created.
- endpoint: [Endpoint|#Endpoint] *(optional)*
- message: [TextMessage|#TextMessage]

## Application

### Model

| Application | |
| --- | --- |
| ```  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41 ``` | ``` {   "id": "Application",   "description": "Details of a Stasis application",   "properties": {     "name": {       "type": "string",       "description": "Name of this application",       "required": true     },     "channel_ids": {       "type": "List[string]",       "description": "Id's for channels subscribed to.",       "required": true     },     "bridge_ids": {       "type": "List[string]",       "description": "Id's for bridges subscribed to.",       "required": true     },     "endpoint_ids": {       "type": "List[string]",       "description": "{tech}/{resource} for endpoints subscribed to.",       "required": true     },     "device_names": {       "type": "List[string]",       "description": "Names of the devices subscribed to.",       "required": true     },     "events_allowed": {       "type": "List[object]",       "description": "Event types sent to the application.",       "required": true     },     "events_disallowed": {       "type": "List[object]",       "description": "Event types not sent to the application.",       "required": true     }   } } ``` |

### Properties

- bridge\_ids: List[string] - Id's for bridges subscribed to.
- channel\_ids: List[string] - Id's for channels subscribed to.
- device\_names: List[string] - Names of the devices subscribed to.
- endpoint\_ids: List[string] - {tech}/{resource} for endpoints subscribed to.
- events\_allowed: [List[object]|#object] - Event types sent to the application.
- events\_disallowed: [List[object]|#object] - Event types not sent to the application.
- name: string - Name of this application
