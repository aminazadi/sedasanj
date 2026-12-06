---
title: FreePBX Open Source - Third Party Module Hosting
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10584615/FreePBX+Open+Source+-+Third+Party+Module+Hosting
system: freepbx
component: FreePBX Open Source - FreePBX 13 and Higher
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

This functionality was added in Framework 13.0.191 and allows you to define an updateURL for a module. When "Check Online" is run Framework will reach out to the server defined in this URL to ask it for updates to this module.

During a "Check Online" procedure in FreePBX's Module Administration page FreePBX will look to see if any modules have an "updateurl" tag. If they do FreePBX will attempt to contact the updateURL server for a JSON file served over an HTTPS connection. It will then display this module upgrade to the end user. If the user decides to upgrade the module then FreePBX will attempt to download the module from the "location" key provided by the JSON file. Both the JSON file and the location provided by the location tag must be provided over a valid HTTPS connection.

This functionality was graciously contributed by miken32 (<https://github.com/FreePBX/framework/pull/40> )

### Modifying module.xml

First you'll need to add your update url to the module.xml file. For more information on the module.xml format please see: module.xml

wide1800https://mycoolhostname.com/modules/mymodule.json]]>

### Setting up a remote json module structure

The FreePBX code requires an HTTPS link to be used for both the update URL JSON and the module download location itself. In these days of [letsencrypt.org](http://letsencrypt.org/) someone hosting their own server has no excuse not to run HTTPS.

On the remote server side you will need to define the module you host through JSON, the format is similar to in layout to module.xml:

wide1800
