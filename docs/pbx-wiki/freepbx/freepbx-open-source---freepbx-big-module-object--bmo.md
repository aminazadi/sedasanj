---
title: FreePBX Open Source - FreePBX Big Module Object (BMO)
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10617134/FreePBX+Open+Source+-+FreePBX+Big+Module+Object+BMO
system: freepbx
component: FreePBX Open Source - FreePBX 12 and Higher
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

## Creating a BMO Module

Create a file called Modulename.class.php in the root of your module directory.  In this example we're creating a pony module, and we're going to call it ponies

To start with, the file /var/www/html/admin/modules/ponies/Ponies.class.php must contain at least:

wide1800

You also need to create a 'module.xml' file that contains the definition of the Module (See module.xml)

The 'FreePBX\_Helpers' class is built in BMO.interface.php, and provides Autoloading of classes, the ability to use $this->getConfig() and $this->setConfig() - the new built in high-performance key/value store, and the management and mitigation of $\_REQUEST responses.

Note that this by itself is not useful at all, and will in fact cause an error to be displayed, because it doesn't contain the public function 'doConfigPageInit()', which, while is not required by the BMO interface, is required by the Hooks class. See the BMO Hooks page for more information.

true
