---
title: FreePBX Open Source - Hooking Backup Settings with a module
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10584666/FreePBX+Open+Source+-+Hooking+Backup+Settings+with+a+module
system: freepbx
component: FreePBX Open Source - Backup 15.x+
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Prerequisite**

This documentation assumes you already understand the hooking process for BMO and will not show that information. Please go HERE for information on BMO Hooks

## Introduction

In some situations you may wish to hook in to the backup process with your module. Below is the places where hooking has been added.

## Universal Hooks

| **Namespace** | **Class** | **Calling Method** | **Arguments** | **Use** | **Description** |
| --- | --- | --- | --- | --- | --- |
| FreePBX\modules | Backup | getBackupSettingsDisplay($id); | $id: the id of the backup settings are being requested for | getAll('backup\_'.$id) : [];   return load\_view(\_\_DIR\_\_.'/views/backupSettings.php',$settings); }]]> | Used to add module settings to the module grid on the backup form. These in turn may be added to the modules json file for additional processing. |
| FreePBX\modules | Backup | processBackupSettings(id, $settings); | $id: the id of the backup settings are being processed for  $settings: Settings specific to this module saved from the backup | setMultiConfig($settings,'backup\_'.$id); }]]> | Used to save/process module settings from the backup form. |
