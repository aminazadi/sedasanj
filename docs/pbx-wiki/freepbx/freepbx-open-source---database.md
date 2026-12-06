---
title: FreePBX Open Source - Database
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10682874/FreePBX+Open+Source+-+Database
system: freepbx
component: FreePBX Open Source - BMO Built-In Classes 12+
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

As we move FreePBX away from using the PearDB object this article can and will largely change. Be warned.

This is a PDO Object, which is already connected to the FreePBX Database.

wide1800sql('SELECT \* FROM admin');
  
//New PDO Style
$sql = 'SELECT \* FROM admin';
$sth = FreePBX::Database()->prepare($sql);
$sth->execute();
$array = $sth->fetchAll(PDO::FETCH\_ASSOC);]]>

Alternatively you can connect to another database to manipulate it's data

wide1800sql('SELECT \* FROM admin');
 
//New PDO Style
$sql = 'SELECT \* FROM admin';
$sth = $database->prepare($sql);
$sth->execute();
$array = $sth->fetchAll(PDO::FETCH\_ASSOC);]]>

#### sql()

wide1800

#### escapeSimple()

wide1800

#### getOne()

wide1800
