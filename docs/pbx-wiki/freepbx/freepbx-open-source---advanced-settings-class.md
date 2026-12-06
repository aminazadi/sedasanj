---
title: FreePBX Open Source - Advanced Settings Class
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10354944/FreePBX+Open+Source+-+Advanced+Settings+Class
system: freepbx
component: FreePBX Open Source - 2.10 and Higher
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

The advanced settings class allows modules to add and/or remove settings from the Advanced Settings Page. Adding and Removing Advanced Settings is extremely easy.

### First Steps

Inside any module simply add:

wide1800

### Adding/Updating Settings Parameters and Initial Values

For each setting we want to add we will reset the $set variable and add an array of specific details for that setting

wide1800

#### Value

Value of the setting **(REQUIRED)**

wide1800

#### Default Value

Same as value **(REQUIRED)**

wide1800

#### Name

Friendly Short Description **(REQUIRED)**

wide1800

#### Description

Long Description for Tooltip **(REQUIRED)**

wide1800

#### Category

Category of the setting **(REQUIRED)**

wide1800

#### Type

type of setting. **(REQUIRED)**

Can be one of these values:

- CONF\_TYPE\_BOOL (Boolean (true/false))
- CONF\_TYPE\_INT (Integer Textbox)
- CONF\_TYPE\_TEXT (Textbox)
- CONF\_TYPE\_DIR (Directory Path Textbox)
- CONF\_TYPE\_SELECT
- CONF\_TYPE\_FSELECT

wide1800

#### Options

Category of the setting **(REQUIRED if using \_SELECT or \_FSELECT)**

wide1800

#### Read Only

Setting is Ready Only. default: *false* **(OPTIONAL)**

wide1800

#### Hidden

Setting is Hidden. default: *false* **(OPTIONAL)**

wide1800

#### Level

 Visual level of setting, value can be used again. default: *0* **(OPTIONAL)**

wide1800

#### Module

module name that owns the setting and if the setting should only exist when the module is installed. If set, uninstalling the module will automatically remove this. **(OPTIONAL)**

wide1800

#### Empty OK

If setting can be blank. default: *true* **(OPTIONAL)**

wide1800

#### Add The Advanced Setting

wide1800define\_conf\_setting('UNQUIECONSTANTNAME',$set,true);]]>

### Changing User Defined Values

The second parameter of set\_conf\_values is a boolean which determines if the value is committed to the database or set temporarily, if set to false you will need to run $freepbx\_conf->commit\_conf\_settings()

wide1800conf\_setting\_exists('UNQUIECONSTANTNAME')) {
    $freepbx\_conf->set\_conf\_values(array('UNQUIECONSTANTNAME' => true), true);
}]]>

### Getting Values

#### Get The User Defined Value (Depreciated in FreePBX 12)

If the second parameter is true it forces the actual database variable to be fetched instead of the in-ram variable

wide1800get\_conf\_setting('UNQUIECONSTANTNAME',true);]]>

#### Get Default Value from install time

wide1800get\_conf\_default\_setting('UNQUIECONSTANTNAME');]]>

#### Get The User Defined Value in FreePBX 12 (The old way still works)

If the second parameter is true it forces the actual database variable to be fetched instead of the in-ram variable

wide1800get('UNQUIECONSTANTNAME',true);]]>
