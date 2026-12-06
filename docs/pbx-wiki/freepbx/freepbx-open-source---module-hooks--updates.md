---
title: FreePBX Open Source - Module Hooks (Updates)
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10289734/FreePBX+Open+Source+-+Module+Hooks+Updates
system: freepbx
component: FreePBX Open Source - FreePBX 15 and Higher
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

16falsedefaultlisttrue

## General Module Hooks

Any code calls in FreePBX can be hooked by other calls. Let's say you have a module called "Pony" but you want to expose a method that other modules could call

### Setup the Hook Call

In the PHP function we need to add a function call to the method(s) we want to expose. In the below function we are getting a list of Pony colors but because we are calling processHooks we are letting any other module in FreePBX return data here as well

wide1800processHooks(); 
}]]>

We can pass processHooks any data we want such as booleans, objects, arrays:

wide1800processHooks($data);
}]]>

Process Hooks will then call all modules which have requested to hook into this method (see below). It will return an array like so:

wide1800processHooks($data);
    /\*\*
     \* $out will look like:
     \* array(
     \*     "FreePBX\Modules\Sipstation" => array("stuff"), //see below as to why this is output
     \*     "calledModuleClassName1" => data,
     \*     "calledModuleClassName2" => data]]>

### Setup the Hook Processor

To be able to hook into the Pony module from other modules you need to tell FreePBX about yourself and what you are trying to request. Here is an example from the AmericanQuarterPony module

First start off by modifying module.xml

wide1800
   
    myPonyColors 
  
]]>

Let's break this apart, every hook will have a declaration, you define that with this line:

wide1800]]>

If the module you are trying to hook into doesn't have a namespace you can omit that, however you can NOT omit class (which is case sensitive)

wide1800]]>

To add a priority to your call just add a "priority" attribute. If no priority attribute is added the priority will be set at 500

wide1800]]>

Next we declare who we are and the method we want to hook into ("callingMethod").

- namespace: The namespace of this module
- class: The class file inside of this module

  - After FreePBX 15+ you have two choices here either the module name (Americanquarterpony which means Americanquarterpony.class.php) or any file that can be autoloaded from within that module's directory. (Colors which means Colors.php)
- callingMethod: The method we want to hook into from the Pony class
- static: should this method be called statically

wide1800]]>

or

wide1800]]>

Finally we add our method name (which is the method that will be called from within Pony), which we have named "myPonyColors":

wide1800myPonyColors]]>

In Americanquarterpony we have now added our method to either Americanquarterpony.class.php or Colors.php:

wide1800

After all of this is through you'll then need to run retrieve\_conf so the caching engine will pickup on your changes.
