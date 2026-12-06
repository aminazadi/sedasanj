---
title: FreePBX Open Source - BMO Hooks
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10355067/FreePBX+Open+Source+-+BMO+Hooks
system: freepbx
component: FreePBX Open Source - FreePBX Big Module Object (BMO)
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

Hooks can be explicitly requested inside a module by defining static functions:

wide1800

Writing files (as part of retrieve\_conf) can be requested by creating the functions

wide1800FreePBX->WriteConfig($config); }]]>

## GUI Hooks

See BMO/GuiHooks.class.php

Note that all the hook function **must** be 'public **static** function' (except for getConfig/writeConfig, documented further down)

### Explicitly intercepting the output of a legacy module, and altering it.

This uses the magic 'INTERCEPT' key, which requests the function 'doGuiIntercept' is called when any of the pages returned are about to be displayed

wide1800 "modules/modulename/pagename.modulename.php");
    // or
    return array("INTERCEPT" => array("modules/modulename/page.moduleame.php", "modules/module2/page.module2.php"));
}
 
public function doGuiIntercept($filename, &$output) {
    if ($filename == "modules/modulename/pagename.modulename.php") {
        $output = "

## I just added this to the top of the page

\n".$output;
    } elseif ( $filename == "modules/anothermodule/anotherpagename.php") {
        $output = "This totally replaces the page  
\n";
    }
}]]>

### Intercepting a GUI Elements page

This is just an array of strings returned by myGuiHooks(). Returning 'core' means that your function doGuiHook will be handed the GUI Elements $currentcomponent after if has been processed by the page. Note that if the page you're requesting doesn't use GUI Elements, you'll need to use the INTERCEPT key, above.

This requires a reload to work.

wide1800 array("modules/modulename/page.moduleame.php", "modules/module2/page.module2.php"));
}
 
public function doGuiHook(&$cc) {
    $cc->addguielem("\_top", new gui\_pageheading('', 'I added a header', false));
}]]>

## Dialplan Hooks

See BMO/DialplanHooks.class.php

wide1800addGlobal('THIS\_IS\_A\_GLOBAL', 'globalsrule');
}]]>

Most modules don't specify a priority, however, to ensure you're run last, you can set your priority to 900 to ensure you're handed a complete $ext object before it is written. You can also return an array:

wide1800

## HTTP Hooks (Config Page Inits)

See BMO/GuiHooks.class.php

wide1800

Note that the 'owning' page will ALWAYS have its callbacks processed first. There is currently no way to hook in prior to the owning page having access to the $\_REQUEST.

## Writing Files (from retrieve\_conf)

See BMO/FileHooks.class.php

wide1800 "Stuff to write to filename");
}
  
public function writeConfig($c) {
    // The output of genConfig is handed to writeConfig, after any hook requests have been processed.
    // Note: That hook hasn't actually been written yet. The code does $mod->writeConfig($mod->genConfig())
     
    $this->FreePBX->WriteConfig($c);
}]]>

Both genConfig and writeConfig must be defined.

## General Module Hooks

Say we created a module called SMS and we want other modules to be able to hook into a certain function from within SMS. The way to do that is as follows.

### Setup the Hook Call

In SMS we need to add this function call to the method we want to expose (Usually in <modulename>.class.php, ex: Sms.class.php):

wide1800processHooks(); 
}]]>

We can pass processHooks any data we want as well:

wide1800processHooks($data);
}]]>

Process Hooks will then call all modules which have requested to hook into SMS (see below). It will return an array like so:

wide1800processHooks($data);
    /\*\*
     \* $out will look like:
     \* array(
     \*     "FreePBX\Modules\Sipstation" => array("stuff"), //see below as to why this is output
     \*     "calledModuleClassName1" => data,
     \*     "calledModuleClassName2" => data]]>

### Setup the Hook Processor

To be able to hook into SMS you need to tell FreePBX about yourself and what you are trying to request. Here is an example from the SIPStation module

First start off by modifying module.xml

wide1800
  
    smsAdaptor
  
]]>

Let's break this apart, every hook will have a declaration, you define that with this line:

wide1800]]>

If the module you are trying to hook into doesn't have a namespace you can omit that, however you can NOT omit class (which is case sensitive)

wide1800]]>

To add a priority to your call just add a "priority" attribute. If no priority attribute is added the priority will be set at 500

wide1800]]>

Next we declare who we are and the method we want to hook into ("callingMethod").

- namespace: The namespace of this module
- class: The class of this module
- callingMethod: The method we want to hook into

wide1800]]>

Finally we add our method name (which is the method that will be called from within SMS), which we have named "smsAdaptor":

wide1800smsAdaptor]]>

In SIPStation we have now added our method:

wide1800

After all of this is through you'll then need to run retrieve\_conf so the caching engine will pickup on your changes.
