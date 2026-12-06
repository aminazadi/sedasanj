---
title: FreePBX Open Source - Restricting Module Installation
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10649945/FreePBX+Open+Source+-+Restricting+Module+Installation
system: freepbx
component: FreePBX Open Source - 2.11 and Higher
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

As of FreePBX 2.11, developers are now able to restrict module installation for reasons such as conflicting modules, compatibility issues, etc. To do this we need to add one function to our module and let module.xml know where to find this function.

In module.xml we introduced the **fileinclude** tag. This tag allows us to include files into FreePBX framework immediately after a module is un/installed. Nested under the fileinclude tag, we can have as may **install** or **uninstall** tags as necessary.

wide1800
    install.inc.php
    uninstall.inc.php
]]>

After telling FreePBX about the file, we still need a way to check the installation of other modules. We do this by adding a **module\_install\_check\_callback** function into the install.inc.php file we told module.xml about above. The purpose of this function is to check for conflicting modules and provide an error message with more information if a conflicting module is attempting to be installed. In the example below, we are working in the OSS endpoint manager and adding the commercial endpoint module as a conflicting module.

The following code snippet assumes that endpointman is already installed, and we are checking against other modules being installed:

wide1800 $v) {
        if (in\_array($k, $conflicting\_mods) && !in\_array($active\_modules[$current\_mod]['status'],array(MODULE\_STATUS\_NOTINSTALLED,MODULE\_STATUS\_BROKEN))) {
            $ret[] = $v['name'];
        }
    }
    if (!empty($ret)) {
        $modules = implode(',',$ret);
        return \_('Failed to install ' . $modules . ' due to the following conflicting module(s): ' . $active\_modules[$current\_mod]['displayname']);
    }
    return TRUE;
}]]>

To do the same check on install of your module, you would do the following:

wide1800

Or combining the two which will do the check both during install and on the install of any other modules:

wide1800 $v) {
            if (in\_array($k, $conflicting\_mods)) {
                $ret[] = $v['name'];
            }
        }
    }
    if (!empty($ret)) {
        $modules = implode(',',$ret);
        return \_('Failed to install due to the following conflicting module(s): ' . $modules);
    }
    return TRUE;
}]]>
