---
title: FreePBX Open Source - BMO Methods 15
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10650232/FreePBX+Open+Source+-+BMO+Methods+15
system: freepbx
component: FreePBX Open Source - FreePBX 15 and Higher
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

FreePBX::Logger() a PSR logging interface using monolog

wide1800addHandler($logger->monoLog, new Monolog\Handler\HipChatHandler("TOKEN", "FreePBX", $name = 'PBXLOG', true));
$logger->logWrite('freepbx','Testing is this thing on?');
$logger->createCustomLog('custom','/var/log/asterisk/mylog.log','INFO');
$logger->logWrite('mymodule','Testing is this thing on?',true,'WARNING');]]>

Handlers can be handled by BMO Hook (see BMO Hooks )

Module: framework

Namespace: FreePBX

|  |  |
| --- | --- |
| **Module** | framework |
| **Namespace** | FreePBX |
| **Class** | Logger |
| **Method** | attachHandlers |
| **Arguments** | SPLObjectStorage $loggers |

wide1800attach($handler);
}
/\*\* Other stuff \*/]]>
