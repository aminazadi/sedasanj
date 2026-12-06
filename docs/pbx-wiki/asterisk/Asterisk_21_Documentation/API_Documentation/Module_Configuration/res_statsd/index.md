---
title: 'res_statsd: StatsD client¶'
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/Module_Configuration/res_statsd/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# res\_statsd: StatsD client

This configuration documentation is for functionality provided by res\_statsd.

## Overview

The 'res\_statsd' module provides an API that allows Asterisk and its modules to send statistics to a StatsD server. It only provides a means to communicate with a StatsD server and does not send any metrics of its own.

An example module, 'res\_chan\_stats', is provided which uses the API exposed by this module to send channel statistics to the configured StatsD server.

More information about StatsD can be found at https://github.com/statsd/statsd

## Configuration File: statsd.conf

### [global]: Global configuration settings

### Since

12.0.0

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| add\_newline | Boolean | no | false | Append a newline to every event. This is useful if you want to fake out a server using netcat (nc -lu 8125) | 12.0.0 |
| enabled | Boolean | no | false | Enable/disable the StatsD module | 12.0.0 |
| meter\_support | Boolean | yes | false | Enable/disable the non-standard StatsD Meter type, if disabled falls back to counter and will append a "\_meter" suffix to the metric name | 16.20.0, 18.6.0 |
| prefix | String |  | false | Prefix to prepend to every metric | 12.0.0 |
| server | IP Address | 127.0.0.1 | false | Address of the StatsD server | 12.0.0 |

### Generated Version

This documentation was generated from Asterisk branch 21 using version GIT
