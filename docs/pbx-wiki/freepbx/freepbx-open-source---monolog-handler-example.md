---
title: FreePBX Open Source - Monolog Handler Example
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10650244/FreePBX+Open+Source+-+Monolog+Handler+Example
system: freepbx
component: FreePBX Open Source - BMO Methods 15
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

A Handler that writes to the FreePBX KV Store

**MonologKVStore.php**

wide1800module = $moduleObj;
        parent::\_\_construct($level,$bubble);
    }
    protected function write(array $record){
        $this->module->setConfig($record['datetime']->format('U'),$record,'monolog');
    }
}]]>

Adding your handler:

**Module.class.php**

wide1800FreePBX->Logger;
$handler = new Handler\MonologHandler($this);
$logger->monolog->pushHandler($handler);
.....]]>
