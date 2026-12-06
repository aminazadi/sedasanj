---
title: 'res_statsd: StatsD client¶'
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Module_Configuration/res_statsd/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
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

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| add\_newline |  |  |  | Append a newline to every event. This is useful if you want to fake out a server using netcat (nc -lu 8125) |  |
| enabled |  |  |  | Enable/disable the StatsD module |  |
| meter\_support |  |  |  | Enable/disable the non-standard StatsD Meter type, if disabled falls back to counter and will append a "\_meter" suffix to the metric name |  |
| prefix |  |  |  | Prefix to prepend to every metric |  |
| server |  |  |  | Address of the StatsD server |  |

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
