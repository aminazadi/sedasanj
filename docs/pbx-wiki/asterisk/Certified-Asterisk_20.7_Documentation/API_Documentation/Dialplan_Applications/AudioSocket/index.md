---
title: AudioSocket()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/AudioSocket/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AudioSocket()

### Synopsis

Transmit and receive audio between channel and TCP socket

### Description

Connects to the given TCP service, then transmits channel audio over that socket. In turn, audio is received from the socket and sent to the channel. Only audio frames will be transmitted.

Protocol is specified at https://docs.asterisk.org/Configuration/Channel-Drivers/AudioSocket/

This application does not automatically answer and should generally be preceeded by an application such as Answer() or Progress().

### Syntax

```
AudioSocket(uuid,service)
```

##### Arguments

- `uuid` - UUID is the universally-unique identifier of the call for the audio socket service. This ID must conform to the string form of a standard UUID.
- `service` - Service is the name or IP address and port number of the audio socket service to which this call should be connected. This should be in the form host:port, such as myserver:9019

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
