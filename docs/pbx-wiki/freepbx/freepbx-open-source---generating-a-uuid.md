---
title: FreePBX Open Source - Generating a UUID
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093059/FreePBX+Open+Source+-+Generating+a+UUID
system: freepbx
component: FreePBX Open Source - FreePBX 14 and Higher
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

wide1800toString();
//Wrap it
public function generateId(){
    return \Ramsey\Uuid\Uuid::uuid4()->toString();
}
$uuid = $this->generateId();]]>
