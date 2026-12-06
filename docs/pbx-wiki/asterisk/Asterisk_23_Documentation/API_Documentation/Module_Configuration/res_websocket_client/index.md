---
title: 'res_websocket_client: Websocket Client Configuration¶'
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Module_Configuration/res_websocket_client/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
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
| [connection\_timeout](#connection_timeout) | Integer | 500 | false | Connection timeout (ms). | 20.15.0, 21.10.0, 22.5.0 |
| [connection\_type](#connection_type) | Custom |  | false | Single persistent connection or per-call configuration. | 20.15.0, 21.10.0, 22.5.0 |
| enable\_pingpongs | Boolean | no | false | Enable WebSocket PING/PONGs.. (optional) | 20.21.0, 22.11.0, 23.5.0 |
| enable\_tcp\_keepalives | Boolean | no | false | Enable TCP Keepalives. (optional) | 20.21.0, 22.11.0, 23.5.0 |
| password | String |  | false | Server authentication password if required. | 20.15.0, 21.10.0, 22.5.0 |
| [pingpong\_interval](#pingpong_interval) | Unsigned Integer | 20 | false | Send WebSocket PINGs at this interval in seconds. (optional) | 20.21.0, 22.11.0, 23.5.0 |
| [pingpong\_probes](#pingpong_probes) | Unsigned Integer | 3 | false | Close the connection after this many missed PONG replies. (optional) | 20.21.0, 22.11.0, 23.5.0 |
| priv\_key\_file | String |  | false | File containing the client's private key. (optional) | 20.15.0, 21.10.0, 22.5.0 |
| protocols | String |  | false | Comma separated list of protocols acceptable to the server. | 20.15.0, 21.10.0, 22.5.0 |
| [proxy\_host](#proxy_host) | String |  | false | Proxy host including port for outbound proxy if required. (optional) | 20.21.0, 22.11.0, 23.5.0 |
| proxy\_password | String |  | false | Proxy authentication password if required. (optional) | 20.21.0, 22.11.0, 23.5.0 |
| proxy\_username | String |  | false | Proxy authentication username if required. (optional) | 20.21.0, 22.11.0, 23.5.0 |
| [reconnect\_attempts](#reconnect_attempts) | Integer | 4 | false | On failure, how many times should reconnection be attempted? | 20.15.0, 21.10.0, 22.5.0 |
| reconnect\_interval | Integer | 500 | false | How often should reconnection be attempted (ms)? | 20.15.0, 21.10.0, 22.5.0 |
| [tcp\_keepalive\_interval](#tcp_keepalive_interval) | Unsigned Integer | 20 | false | Send keepalives at this interval in seconds. (optional) | 20.21.0, 22.11.0, 23.5.0 |
| [tcp\_keepalive\_probes](#tcp_keepalive_probes) | Unsigned Integer | 3 | false | Close the connection after this many missed replies. (optional) | 20.21.0, 22.11.0, 23.5.0 |
| tcp\_keepalive\_time | Unsigned Integer | 20 | false | Start sending keepalives when no data has been sent for this many seconds. (optional) | 20.21.0, 22.11.0, 23.5.0 |
| tls\_enabled | Boolean | no | false | Enable TLS | 20.15.0, 21.10.0, 22.5.0 |
| type | None |  | false | Must be "websocket\_client". | 20.15.0, 21.10.0, 22.5.0 |
| uri | String |  | false | Full URI to remote server. | 20.15.0, 21.10.0, 22.5.0 |
| username | String |  | false | Server authentication username if required. | 20.15.0, 21.10.0, 22.5.0 |
| verify\_server\_cert | Boolean | yes | false | If set to true, verify the server's certificate. (optional) | 20.15.0, 21.10.0, 22.5.0 |
| verify\_server\_hostname | Boolean | yes | false | If set to true, verify that the server's hostname matches the common name in it's certificate. (optional) | 20.15.0, 21.10.0, 22.5.0 |
| [write\_timeout](#write_timeout) | Integer | 0x7fffffff | false | Write timeout (ms). | 20.22.0, 22.12.0, 23.6.0, 24.0.0 |

#### Configuration Option Descriptions

##### connection\_timeout

Since: 20.15.0, 21.10.0, 22.5.0

The maximum number of milliseconds to wait for a connection to the WebSocket server to succeed. If the timer expires, reconnection will be attempted based on the settings of the 'reconnect\_attempts' and 'reconnect\_interval' parameters.

##### connection\_type

Since: 20.15.0, 21.10.0, 22.5.0

- `persistent` - Single persistent connection for all calls.
- `per_call_config` - New connection for each call to the Stasis() dialplan app.

##### pingpong\_interval

Since: 20.21.0, 22.11.0, 23.5.0

If a reply isn't received by the time the next PING is due to be sent, it's considered missed so this option also controls how long it takes to detect a failure.

##### pingpong\_probes

Since: 20.21.0, 22.11.0, 23.5.0

If a reply isn't received by the time the next PING is due to be sent, it's considered missepingd. The time to detect a failure is therefore between (probes \* interval) and ((probes + 1) \* interval) seconds. If the connection closes and reconnect\_interval reconnect\_attempts are set, a new connection will be attempted using those parameters.

##### proxy\_host

Since: 20.21.0, 22.11.0, 23.5.0

If an outbound proxy is required to reach the websocket server, specify a host in the form ':<port7gt;'. Currently only http (non-TLS) proxies are supported although the tunnelled connection to the websocket server can have TLS enabled.

##### reconnect\_attempts

Since: 20.15.0, 21.10.0, 22.5.0

For per\_call connections, this is the number of (re)connection attempts to make before returning an and terminating the call. Persistent connections always retry forever but this setting will control how often failure messages are logged.

##### tcp\_keepalive\_interval

Since: 20.21.0, 22.11.0, 23.5.0

If a reply isn't received by the time the next keepalive is due to be sent, it's considered missed so this option also controls how long it takes to detect a failure.

##### tcp\_keepalive\_probes

Since: 20.21.0, 22.11.0, 23.5.0

If a reply isn't received by the time the next keepalive is due to be sent, it's considered missed. The time to detect a failure is therefore between (probes \* interval) and ((probes + 1) \* interval) seconds. If the connection closes and reconnect\_interval reconnect\_attempts are set, a new connection will be attempted using those parameters.

##### write\_timeout

Since: 20.22.0, 22.12.0, 23.6.0, 24.0.0

The maximum number of milliseconds to wait for a write to the WebSocket to succeed. If this connection is used by chan\_websocket, the WebSocket will be closed and the channel hung up when the timeout is reached. The default value is set by the module creating the client.

Note

Success means the write request was accepted by the operating system and does not imply the payload was actually transmitted or received by the server.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
