---
title: FreePBX Open Source - Bootstrap tables
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10584627/FreePBX+Open+Source+-+Bootstrap+tables
system: freepbx
component: FreePBX Open Source - Uniformity Guidelines
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

The FreePBX Framework for 13 includes a project called [Bootstrap-Table](https://github.com/wenzhixin/bootstrap-table/)

- [External Documentation](http://bootstrap-table.wenzhixin.net.cn/documentation/)
- [External Examples](http://bootstrap-table.wenzhixin.net.cn/examples/)

This component allows dynamically generated tables using JSON data.

Example Usage:

Build out your table as a standard bootstrap table. The "data-field" attribute should match the JSON response 'name'=>'value';

**HTML**

wide1800

|  |  |
| --- | --- |

]]>

If you want to turn an already generated table into a bootstrap table just remove both "data-url" and "data-cache" from the table setup above. Bootstrap table will take care of the rest for you.

You may also pass a data-formatter variable to process the JSON data in to formatted HTML which then shows up in the field.

value: Value of data field

row: array representing row

index: Index of the current row

**JavaScript**

wide1800';
    html += ' ';
    return html;
}]]>

If you need to bind to classes or IDs within the table you need to first bind to the table loader. If you don't then your binds will never work. See below:

wide1800

In your doConfigPageInit for your module class you can add in a JSON action to dynamically return JSON data. This data can also be acquired through the native BMO ajax handlers which is probably more secure.

**configPageInit PHP** Expand source

BMO AJAX call

**AJAX PHP**

wide1800
