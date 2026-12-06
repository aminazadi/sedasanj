---
title: StatsD()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/StatsD/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# StatsD()

### Synopsis

Allow statistics to be passed to the StatsD server from the dialplan.

### Since

13.20.0, 15.3.0

### Description

This dialplan application sends statistics to the StatsD server specified inside of 'statsd.conf'.

### Syntax

```
StatsD(metric_type,statistic_name,value,[sample_rate])
```

##### Arguments

- `metric_type` - The metric type to be sent to StatsD. Valid metric types are 'g' for gauge, 'c' for counter, 'ms' for timer, and 's' for sets.
- `statistic_name` - The name of the variable to be sent to StatsD. Statistic names cannot contain the pipe (|) character.
- `value` - The value of the variable to be sent to StatsD. Values must be numeric. Values for gauge and counter metrics can be sent with a '+' or '-' to update a value after the value has been initialized. Only counters can be initialized as negative. Sets can send a string as the value parameter, but the string cannot contain the pipe character.
- `sample_rate` - The value of the sample rate to be sent to StatsD. Sample rates less than or equal to 0 will never be sent and sample rates greater than or equal to 1 will always be sent. Any rate between 1 and 0 will be compared to a randomly generated value, and if it is greater than the random value, it will be sent.

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
