---
title: 'res_prometheus: Resource for integration with Prometheus¶'
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Module_Configuration/res_prometheus/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# res\_prometheus: Resource for integration with Prometheus

This configuration documentation is for functionality provided by res\_prometheus.

## Configuration File: prometheus.conf

### [general]: General settings.

### Since

17.0.0

The *general* settings section contains information to configure Asterisk to serve up statistics for a Prometheus server.

Note

You must enable Asterisk's HTTP server in *http.conf* for this module to function properly!

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| [auth\_password](#auth_password) | String |  | false | Password to use for Basic Auth. | 17.0.0 |
| auth\_realm | String | Asterisk Prometheus Metrics | false | Auth realm used in challenge responses | 17.0.0 |
| [auth\_username](#auth_username) | String |  | false | Username to use for Basic Auth. | 17.0.0 |
| [bridges\_detail\_metrics\_enabled](#bridges_detail_metrics_enabled) | Boolean | yes | false | Enable or disable asterisk\_bridges\_channels\_count metric. | 20.22.0, 22.12.0, 23.6.0, 24.1.0 |
| [channels\_detail\_metrics\_enabled](#channels_detail_metrics_enabled) | Boolean | yes | false | Enable or disable asterisk\_channels\_state and asterisk\_channels\_duration\_seconds metrics. | 20.22.0, 22.12.0, 23.6.0, 24.1.0 |
| [core\_metrics\_enabled](#core_metrics_enabled) | Boolean | yes | false | Enable or disable core metrics. | 17.0.0 |
| [enabled](#enabled) | Boolean | no | false | Enable or disable Prometheus statistics. | 17.0.0 |
| uri | String |  | false | The HTTP URI to serve metrics up on. | 17.0.0 |

#### Configuration Option Descriptions

##### auth\_password

Since: 17.0.0

If set, this is used in conjunction with *auth\_username* to require Basic Auth for all requests to the Prometheus metrics. Note that setting this without *auth\_username* will not do anything.

##### auth\_username

Since: 17.0.0

If set, use Basic Auth to authenticate requests to the route specified by *uri*. Note that you will need to configure your Prometheus server with the appropriate auth credentials.

If set, *auth\_password* must also be set appropriately.

Warning

It is highly recommended to set up Basic Auth. Failure to do so may result in useful information about your Asterisk system being made easily scrapable by the wide world. Consider yourself duly warned.

##### bridges\_detail\_metrics\_enabled

Since: 20.22.0, 22.12.0, 23.6.0, 24.1.0

bridges\_detail\_metrics\_enabled defaults to yes to maintain backward‑compatibility. Set to no to disable the high‑cardinality bridge detail metrics.

- `no`
- `yes`

##### channels\_detail\_metrics\_enabled

Since: 20.22.0, 22.12.0, 23.6.0, 24.1.0

channels\_detail\_metrics\_enabled defaults to yes to maintain backward‑compatibility. Set to no to disable the high‑cardinality channel detail metrics.

- `no`
- `yes`

##### core\_metrics\_enabled

Since: 17.0.0

Core metrics show various properties of the Asterisk system, including how the binary was built, the version, uptime, last reload time, etc. Generally, these options are harmless and should always be enabled. This option mostly exists to disable output of all options for testing purposes, as well as for those foolish souls who really don't care what version of Asterisk they're running.

- `no`
- `yes`

##### enabled

Since: 17.0.0

- `no`
- `yes`

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
