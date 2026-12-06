---
title: FreePBX Open Source - PDO Cheatsheet
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10092969/FreePBX+Open+Source+-+PDO+Cheatsheet
system: freepbx
component: FreePBX Open Source - FreePBX 12 and Higher
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

16falsedefaultlisttrue

## Introduction

FreePBX has deprecated the use of PEAR and is transitioning to [PDO](http://php.net/manual/en/book.pdo.php). All new code should be written using PDO.

## PDO Resources

- <https://phpdelusions.net/pdo>
- <http://www.phptherightway.com/#pdo_extension>
- <http://wiki.hashphp.org/PDO_Tutorial_for_MySQL_Developers>
- <http://php.net/manual/en/book.pdo.php>

## The Object

 You should no longer use

wide1800

To use PDO outside a BMO class you can create the object as needed.

wide1800

Note you can use $db inside of the scope of a function. If you try to use is outside of a function it will collide with the global $db and break stuff in a nonsensical way.

Within a Class you can add the handle to your construct then reference it anywhere in your class as $this->Database;

wide1800FreePBX = $freepbx;
    $this->db = $freepbx->Database;
    ....]]>

## Examples

Fetch all items as an associated array or false

wide1800Database;
    $sql = 'SELECT \* FROM foo';
    $stmt = $dbh->prepare($sql);
    $stmt->execute();
    return $stmt->fetchAll(\PDO::FETCH\_ASSOC);
}]]>

Fetch all items in an associated array by id or false

wide1800Database;
    $sql = 'SELECT \* FROM foo WHERE id = :id';
    $stmt = $dbh->prepare($sql);
    $stmt->execute(array(':id' => $id));
    return $stmt->fetchAll(\PDO::FETCH\_ASSOC);
}]]>

Insert an Item and return id or false

wide1800Database;
    $sql = 'INSERT INTO foo (bar,baz) VALUES (:bar, :baz)';
    $stmt = $dbh->prepare($sql);
    $ret = $stmt->execute(array(':bar' => $item, ':baz' => $item2));
    if($ret){
        return $dbh->lastInsertId();
    }
    return $ret; //Will likely be false if you got here
}]]>

Get one row as an associative array or false;

wide1800Database;
    $sql = 'SELECT \* FROM foo WHERE id = :id LIMIT 1';
    $stmt = $dbh->prepare($sql);
    $stmt->execute(array(':id' => $id));
    return $stmt->fetch(\PDO::FETCH\_ASSOC);
}]]>

## Exceptions

You may wish to allow some exceptions and not have them bomb everything. You can catch exceptions in a try catch.

| **Exception code** | **Description** |
| --- | --- |
| 42S21 | Column Exists |
| 42S02 | Table does not exist |

wide1800prepare($sql);
try {
    $stmt->execute();
    \out(\_("ok"));
} catch (\PDOException $e) {
    //We are ok with 42S21 because we are trying to add a column and it says that column is present.
    if($e->getCode() == '42S21'){
        \out(\_("Column present"));
    }else{
        //All other exceptions are bad.
        \out($e->getMessage());
        throw $e;
    }
}]]>
