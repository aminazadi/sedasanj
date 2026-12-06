---
title: FreePBX Open Source - KVStore
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10650006/FreePBX+Open+Source+-+KVStore
system: freepbx
component: FreePBX Open Source - FreePBX 12 and Higher
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

## What?

FreePBX offers a method of storing data without maintaining tables or making direct database calls.

## Why?

- Using the KVStore allows more flexibility in the future if there is a desire to move from mysql to another technology.
- Using the KVStore allows you to develop without making constant changes to a table that may need to be migrated over and over.
- The KVStore allows for uniform sanitization keeping the code more secure.

## How?

### Your class

wide1800FreePBX = $freepbx;
    }
     
    public function insertSingle($key,$value){
        $this->setConfig($key,$value);
    }
 
 
    public function getSingle($key){
        return $this->getConfig($key);
    }
 
 
    public function deleteSingle($key){
        $this->setConfig($key)
    }
    public function insertGroup($id, $itemsArray){
        foreach($itemsArray as $key => $value){
            $this->setConfig($key,$value,$id);
        }
    }
    public function getGroup($id){
        return $this->getAll($id)l
    }
    public function deleteGroup($id){
        $this->delById($id);
    }
}]]>
