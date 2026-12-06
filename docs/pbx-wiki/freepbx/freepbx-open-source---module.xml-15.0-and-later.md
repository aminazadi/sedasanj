---
title: FreePBX Open Source - Module.xml 15.0 and later
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10551950/FreePBX+Open+Source+-+Module.xml+15.0+and+later
system: freepbx
component: FreePBX Open Source - module.xml
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Breaking changes and deprecation

Modules can declare potentially breaking installs and deprecation. Optional fields provide a default value where needed. You can add multiple conflicts wrapped in a module section.

| **Field** | **Description** | **Optional** | **Types** |
| --- | --- | --- | --- |
| rawname | The rawname of the item that conflicts, such as 'blacklist' |  | deprecated, conflict |
| version | If operator is not defined then test is greater than or equal to. | X | deprecated, conflict |
| type | Either deprecation or conflict. |  | deprecated, conflict |
| replace | The name of a replacement module if one exists. | X | deprecated |
| errormessage | A custom error message that replaces the default general error. A place holder RAW\_NAME is replaced with the conflicting rawname | X | deprecated, conflict |
| replaceerrormessage | A custom error message  for a deprecated module with a replacement available. A place holder RAW\_NAME is replaced with the replacement rawname an of the old module REPLACE\_NAME as a placeholder for the Replacement rawname | X | deprecated |
| versionerrormessage | A custom error message  for a module affected at a specific version. A place holder RAW\_NAME is replaced with the replacement rawname | X | conflict |

The following declares barmodule deprecated at 15.0.1.

**Example of deprecation**

wide1800
   
      barmodule
      15.0.1
      deprecated
      bazmodule
      The module RAW\_NAME no longer does the thing.
      The module RAW\_NAME has been replaced by REPLACE\_NAME
   
]]>

The following shows module conflicts that may break the system

**Example of breaking changes**

wide1800
   
      foomodule
      ge 15.0.1
      conflict
      The module RAW\_NAME performs a conflicting function and should not be installed with this module
      The module RAW\_NAME at 15.0.1 may break functionality of foomodule and should not be installed with this module
   
]]>
