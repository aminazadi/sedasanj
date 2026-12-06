---
title: 'res_pjproject: pjproject common configuration¶'
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Module_Configuration/res_pjproject/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# res\_pjproject: pjproject common configuration

This configuration documentation is for functionality provided by res\_pjproject.

## Configuration File: pjproject.conf

### [startup]: Asterisk startup time options for PJPROJECT

Note

The id of this object, as well as its type, must be 'startup' or it won't be found.

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| [log\_level](#log_level) |  | 2 |  | Initial maximum pjproject logging level to log. |  |
| type |  |  |  | Must be of type 'startup'. |  |

#### Configuration Option Descriptions

##### log\_level

Valid values are: 0-6, and default

Note

This option is needed very early in the startup process so it can only be read from config files because the modules for other methods have not been loaded yet.

### [log\_mappings]: PJPROJECT to Asterisk Log Level Mapping

### Since

13.8.0

Warnings and errors in the pjproject libraries are generally handled by Asterisk. In many cases, Asterisk wouldn't even consider them to be warnings or errors so the messages emitted by pjproject directly are either superfluous or misleading. The 'log\_mappings' object allows mapping the pjproject levels to Asterisk levels, or nothing.

Note

The id of this object, as well as its type, must be 'log\_mappings' or it won't be found.

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| asterisk\_debug | String |  | false | A comma separated list of pjproject log levels to map to Asterisk LOG\_DEBUG. | 13.8.0 |
| asterisk\_error | String |  | false | A comma separated list of pjproject log levels to map to Asterisk LOG\_ERROR. | 13.8.0 |
| asterisk\_notice | String |  | false | A comma separated list of pjproject log levels to map to Asterisk LOG\_NOTICE. | 13.8.0 |
| asterisk\_trace | String |  | false | A comma separated list of pjproject log levels to map to Asterisk LOG\_TRACE. | 16.21.0, 18.7.0 |
| asterisk\_verbose | String |  | false | A comma separated list of pjproject log levels to map to Asterisk LOG\_VERBOSE. | 13.8.0 |
| asterisk\_warning | String |  | false | A comma separated list of pjproject log levels to map to Asterisk LOG\_WARNING. | 13.8.0 |
| type | None |  | false | Must be of type 'log\_mappings'. | 13.8.0 |

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
