---
title: FreePBX Open Source - BMO Self_Helper
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10289567/FreePBX+Open+Source+-+BMO+Self_Helper
system: freepbx
component: FreePBX Open Source - FreePBX Big Module Object (BMO)
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

Self\_Helper implements all of BMO's Autoloading facilities, and is part of FreePBX\_Helpers

It implements \_\_construct, \_\_get and \_\_call, as well as the autoloader itself.  This allows you to use $this->Modulename inside any BMO Object that extends FreePBX\_Helpers.

<http://git.freepbx.org/projects/FREEPBX/repos/framework/browse/amp_conf/htdocs/admin/libraries/BMO/Self_Helper.class.php?at=refs%2Fheads%2Fdevelop>
