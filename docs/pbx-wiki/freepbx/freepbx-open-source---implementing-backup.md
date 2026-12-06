---
title: FreePBX Open Source - Implementing Backup
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10355243/FreePBX+Open+Source+-+Implementing+Backup
system: freepbx
component: FreePBX Open Source - Backup 15.x+
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

# Introduction

The new FreePBX backup now allows each module to handle their own data.  To see modules that implement the new backup you can run the command: fwconsole bu --Implemented

Technical Debt

Please note in 15 the backup and restore methods are removed. Please remove these from the modules BMO class. They are unimplemented.

# The Files

Implementation uses 2 classes. One class for each purpose.

- rawname/Backup.php
- rawname/Restore.php

# Skeleton Files

You can copy these from the backup directory then change the module name as required.

wide1800

# The Code

### Backup.php

**Backup.php**

wide1800FreePBX
  }
}]]>

### Restore.php

**Restore.php**

wide1800FreePBX
    //$this->tmpdir
  }
}]]>

# Namespaces

- The namespace should be FreePBX\modules\Rawname
- This module uses FreePBX\modules\Backup as Base

wide1800wide1800

# Logging

Backup.php and Restore.php both implement a backend logger which you can utilize as such:

wide1800log($msg,$level);]]>

If $level is not set then the default level will be used which is INFO, you can also use the following levels:

- DEBUG
- NOTICE
- WARNING
- ERROR
- CRITICAL
- ALERT
- EMERGENCY
- INFO

# Backup.php

## Backup Module Variables

By default the class inherits:

- **$this→FreePBX:** The FreePBX BMO Object
- **$this→backupObj:** The Backup BMO Object

## Backup Module Methods

### Backup configuration methods

- **addConfig:**Used to add a single configuration to the configs array

  addConfig($key, $settings)]]>
- **addConfigs:** Used to add configuration as an array

  addConfigs(array $configs);]]>
- **addDependency:**Add a single dependency for this module

  addDependency($string);]]>
- **addDirectories:**Add multiple Directories

  addDirectories($array);]]>
- **addFile:**Add Single file to Files List

  addFile($filename,$path,$base,$type);]]>
- **addSplFile:** Similar to addFile except you can use splfile info to generate what you need

  addSplFile($file);]]>

### Backup Overridable methods

- **runBackup:** This is where your main logic goes. This method is called when a backup is requested

### Backup Helper Methods

- **dumpAll:** Dumps all relevant settings into a multidimensional array

  dumpAll()]]>
- **dumpAdvancedSettings:** Dumps Module's Advanced Settings into an array

  dumpAdvancedSettings()]]>
- **dumpFeatureCodes:** Dumps module's feature codes into an array

  dumpFeatureCodes()]]>
- **dumpTables:** Dumps module's database tables into an array

  dumpTables()]]>
- **dumpKVStore:** Dumps module's Key Value store entries into an array

  dumpKVStore()]]>

# Restore.php

## Restore Module Variables

By default you will have access to:

- **$this→FreePBX:** The FreePBX BMO Object
- **$this→backupObj:** The Backup BMO Object
- **$this→tmpdir:** Where files are extracted to

## Restore Module Methods

### Restore configuration methods

- **getConfigs:** Get the configurations as a multidimensional array for said module

  getConfigs();]]>
- **getFiles:** Gets the file list for said module

  getFiles();]]>
- **getDirectories:** Gets the list of directories

  getDirectories();]]>
- **getDependencies:** Gets the list of dependencies for said module

  getDependencies();]]>
- **getVersion:** Get's the version of the module being restored

  getVersion();]]>

### Restore Overridable methods

- **runRestore:**This is where your main logic goes. This method is called when a restore is requested
- **reset:** Typically during restore modules are "reset" by uninstalling and reinstalling the module by executing the reset() method. You can override this in your own class to prevent the default action or perform other actions

### Restore Helper Methods

- **importAll:** This function expects a multidimensional array in the format returned from the backup method dumpAll()

  importAll([
    'settings' => [],
    'features' => [],
    'tables' => [],
    'kvstore' => []
  ]);]]>
- **importAdvancedSettings:** This function expects an array in the format returned from the backup method dumpAdvancedSettings()

  importAdvancedSettings([
    'KEYWORD' => 'value'
  ]);]]>
- **importFeatureCodes:** This function expects an array in the format returned from the backup method dumpFeatureCodes()

  importFeatureCodes([
    'keyword' => [
      'customcode' => '',
      'enabled' => true
    ]
  ]);]]>
- **importAstDB:** Expects a multidimensional array in the format of key => children => child => value

  importAstDB([
    'family' => [
      'child' => 'value'
    ]
  ]);]]>
- **importTables:** This function expects an array in the format returned from the backup method dumpTables()

  importTables([
    'table\_from\_database' => [
      [
        'col1' => 'val1'
      ]
    ]
  ]);]]>
- **importKVStore:** This function expects an array in the format returned from the backup method dumpKVStore()

  importKVStore([
    'id' => [
      'key' => 'val'
    ]
  ]);]]>
- **addDataToTableFromArray:**This is used by the importTables() method above

  addDataToTableFromArray($table, $data, $delete);]]>

## Legacy Restore

Restore legacy methods are added to the same Restore.php class file as the 15+ restore. They do not conflict.

### Legacy Restore Configuration Methods

- **getVersion:** Get's the version of the module being restored

  getVersion();]]>

### Legacy Restore Overridable methods

- **processLegacy:** Process Legacy Method used by other modules
- **reset:** Typically during restore modules are "reset" by uninstalling and reinstalling the module by executing the reset() method. You can override this in your own class to prevent the default action or perform other actions

### Legacy Restore Helper Methods

- **restoreLegacyAll:** Simply send this method the $pdo handler for the temporary database and it will run through all functions below and try to determine what needs to be restored

  restoreLegacyAll($pdo)]]>
- **restoreLegacyDatabaseKvstore:** Simply send this method the $pdo handler for the temporary database and it will run through only the database and kvstore methods below and try to determine what needs to be restored

  restoreLegacyDatabaseKvstore($pdo)]]>
- **restoreLegacyDatabase:** Simply send this method the $pdo handler for the temporary database and it will run through only the database methods below and try to determine what needs to be restored

  restoreLegacyDatabase($pdo)]]>
- **restoreLegacyFeatureCodes:** Simply send this method the $pdo handler for the temporary database and it will run restore only the legacy feature codes

  restoreLegacyFeatureCodes($pdo)]]>
- **restoreLegacySettings:** Simply send this method the $pdo handler for the temporary database and it will run restore only the legacy advanced settings

  restoreLegacySettings($pdo)]]>
- **restoreLegacyKvstore:**Simply send this method the $pdo handler for the temporary database and it will run restore only the legacy key/value store

  restoreLegacyKvstore($pdo)]]>
