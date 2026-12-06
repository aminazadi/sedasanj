---
title: FreePBX Open Source - Filestore Module
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10617333/FreePBX+Open+Source+-+Filestore+Module
system: freepbx
component: FreePBX Open Source - FreePBX 15 and Higher
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

16falsedefaultlisttrue

## Implementation

When calling driver based methods such as FreePBX::Filestore→put('FTP',1,foo.tar.gz);  you should wrap it in a try catch.

- Exception code 501 method not implemented in driver
- Exception code 404 Driver not implemented

## Methods

### listAll

|  |  |
| --- | --- |
| **Description** | List all filestore types and locations |
| **Example** | FreePBX::Filestore()→listAll('all');  FreePBX::Filestore()→listAll(array('general','backup'));  Argument can be a string or an array.   - all - returns all (default) - general - Types can be used anywhere - backup - Types that only supported for backup/restore operations - read - Types you can read. - write - Types you can write to |
| **Returns** | array()  array(             'FTP',             'SSH',         ),         'locations' => array(             'FTP' => array(                 array(                     'id' => 1,                     'name' => 'Name',                     'description'                 ),                 array(                     'id' => 2,                     'name' => 'Name',                     'description'                   ),             ),             'SSH' => array(                 array(                     'id' => 1,                     'name' => 'Name',                     'description'                   ),                 array(                     'id' => 2,                     'name' => 'Name',                     'description'                 ),             ),         ),     );]]> |

## Additional Resources

true
