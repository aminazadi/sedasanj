---
title: 'res_websocket_client: Websocket Client Configuration¶'
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Module_Configuration/res_websocket_client/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# res\_websocket\_client: Websocket Client Configuration

This configuration documentation is for functionality provided by res\_websocket\_client.

## Configuration File: websocket\_client.conf

### [websocket\_client]: Websocket Client Configuration

### Since

20.15.0, 21.10.0, 22.5.0

These config objects are currently shared by the following Asterisk capabilities:

- `chan_websocket` - The WebSocket channel driver.
- `res_ari` - ARI Outbound WebSockets.  
   They may have more specific information or restrictions on the parameters below.

Example: websocket\_client.conf

```
;
; A connection for use by chan_websocket
[media_connection1]
type = websocket_client
uri = ws://localhost:8787
protocols = media
username = media_username
password = media_password
connection_type = per_call_config
connection_timeout = 500
reconnect_interval = 500
reconnect_attempts = 5
tls_enabled = no
;
; A TLS connection for use by ARI Outbound Websocket
[ari_connection1]
type = websocket_client
uri = wss://localhost:8765
protocols = ari
username = some_username
password = some_password
connection_type = persistent
connection_timeout = 500
reconnect_interval = 500
reconnect_attempts = 5
tls_enabled = yes
ca_list_file = /etc/pki/tls/cert.pem
verify_server_cert = no
verify_server_hostname = no
```

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| ca\_list\_file | String |  | false | File containing the server's CA certificate. (optional) | 20.15.0, 21.10.0, 22.5.0 |
| ca\_list\_path | String |  | false | Path to a directory containing one or more hashed CA certificates. (optional) | 20.15.0, 21.10.0, 22.5.0 |
| cert\_file | String |  | false | File containing a client certificate. (optional) | 20.15.0, 21.10.0, 22.5.0 |
| connection\_timeout | Integer | 500 | false | Connection timeout (ms). | 20.15.0, 21.10.0, 22.5.0 |
| [connection\_type](#connection_type) | Custom |  | false | Single persistent connection or per-call configuration. | 20.15.0, 21.10.0, 22.5.0 |
| password | String |  | false | Server authentication password if required. | 20.15.0, 21.10.0, 22.5.0 |
| priv\_key\_file | String |  | false | File containing the client's private key. (optional) | 20.15.0, 21.10.0, 22.5.0 |
| protocols | String |  | false | Comma separated list of protocols acceptable to the server. | 20.15.0, 21.10.0, 22.5.0 |
| [reconnect\_attempts](#reconnect_attempts) | Integer | 4 | false | On failure, how many times should reconnection be attempted? | 20.15.0, 21.10.0, 22.5.0 |
| reconnect\_interval | Integer | 500 | false | How often should reconnection be attempted (ms)? | 20.15.0, 21.10.0, 22.5.0 |
| tls\_enabled | Boolean | no | false | Enable TLS | 20.15.0, 21.10.0, 22.5.0 |
| type | None |  | false | Must be "websocket\_client". | 20.15.0, 21.10.0, 22.5.0 |
| uri | String |  | false | Full URI to remote server. | 20.15.0, 21.10.0, 22.5.0 |
| username | String |  | false | Server authentication username if required. | 20.15.0, 21.10.0, 22.5.0 |
| verify\_server\_cert | Boolean | yes | false | If set to true, verify the server's certificate. (optional) | 20.15.0, 21.10.0, 22.5.0 |
| verify\_server\_hostname | Boolean | yes | false | If set to true, verify that the server's hostname matches the common name in it's certificate. (optional) | 20.15.0, 21.10.0, 22.5.0 |

#### Configuration Option Descriptions

##### connection\_type

Since: 20.15.0, 21.10.0, 22.5.0

- `persistent` - Single persistent connection for all calls.
- `per_call_config` - New connection for each call to the Stasis() dialplan app.

##### reconnect\_attempts

Since: 20.15.0, 21.10.0, 22.5.0

For per\_call connections, this is the number of (re)connection attempts to make before returning an and terminating the call. Persistent connections always retry forever but this setting will control how often failure messages are logged.

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
