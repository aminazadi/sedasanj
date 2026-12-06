---
title: TransportDetail - [res_pjsip]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Events/TransportDetail/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# TransportDetail - [res\_pjsip]

### Synopsis

Provide details about an authentication section.

### Since

12.6.0

### Syntax

```
Event: TransportDetail
ObjectType: <value>
ObjectName: <value>
Protocol: <value>
Bind: <value>
AsycOperations: <value>
CaListFile: <value>
CaListPath: <value>
CertFile: <value>
PrivKeyFile: <value>
Password: <value>
ExternalSignalingAddress: <value>
ExternalSignalingPort: <value>
ExternalSignalingHostname: <value>
ExternalMediaAddress: <value>
Domain: <value>
VerifyServer: <value>
VerifyClient: <value>
RequireClientCert: <value>
Method: <value>
Cipher: <value>
LocalNet: <value>
Tos: <value>
Cos: <value>
WebsocketWriteTimeout: <value>
AllowReload: <value>
AllowWildcardCerts: <value>
SymmetricTransport: <value>
TcpKeepaliveEnable: <value>
TcpKeepaliveIdleTime: <value>
TcpKeepaliveIntervalTime: <value>
TcpKeepaliveProbeCount: <value>
EndpointName: <value>
```

##### Arguments

- `ObjectType` - The object's type. This will always be 'transport'.
- `ObjectName` - The name of this object.
- `Protocol` - Protocol to use for SIP traffic
- `Bind` - IP Address and optional port to bind to for this transport
- `AsycOperations` - Number of simultaneous Asynchronous Operations, can no longer be set, always set to 1
- `CaListFile` - File containing a list of certificates to read (TLS ONLY, not WSS)
- `CaListPath` - Path to directory containing a list of certificates to read (TLS ONLY, not WSS)
- `CertFile` - Certificate file for endpoint (TLS ONLY, not WSS)
- `PrivKeyFile` - Private key file (TLS ONLY, not WSS)
- `Password` - Password required for transport
- `ExternalSignalingAddress` - External address for SIP signalling
- `ExternalSignalingPort` - External port for SIP signalling
- `ExternalSignalingHostname` - Value to use in SIP Contact and Via headers as hostname
- `ExternalMediaAddress` - External IP address to use in RTP handling
- `Domain` - Domain the transport comes from
- `VerifyServer` - Require verification of server certificate (TLS ONLY, not WSS)
- `VerifyClient` - Require verification of client certificate (TLS ONLY, not WSS)
- `RequireClientCert` - Require client certificate (TLS ONLY, not WSS)
- `Method` - Method of SSL transport (TLS ONLY, not WSS)
- `Cipher` - Preferred cryptography cipher names (TLS ONLY, not WSS)
- `LocalNet` - Network to consider local (used for NAT purposes).
- `Tos` - Enable TOS for the signalling sent over this transport
- `Cos` - Enable COS for the signalling sent over this transport
- `WebsocketWriteTimeout` - The timeout (in milliseconds) to set on WebSocket connections.
- `AllowReload` - Allow this transport to be reloaded.
- `AllowWildcardCerts` - Allow use of wildcards in certificates (TLS ONLY)
- `SymmetricTransport` - Use the same transport for outgoing requests as incoming ones.
- `TcpKeepaliveEnable` - Enable TCP keepalive
- `TcpKeepaliveIdleTime` - Idle time before the first TCP keepalive probe is sent
- `TcpKeepaliveIntervalTime` - Interval between TCP keepalive probes
- `TcpKeepaliveProbeCount` - Maximum number of TCP keepalive probes
- `EndpointName` - The name of the endpoint associated with this information.

### Class

COMMAND

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
