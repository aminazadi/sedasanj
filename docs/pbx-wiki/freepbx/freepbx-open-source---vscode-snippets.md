---
title: FreePBX Open Source - vscode snippets
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10355328/FreePBX+Open+Source+-+vscode+snippets
system: freepbx
component: FreePBX Open Source - FreePBX Development
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

On OSX: Code>preferences>User Snippits>Language html

**php.json**

wide1800",
 "

",
 "

",
 "

",
 "

",
 " ",
 " ",
 "

",
 "

",
 " ",
 "

",
 "

",
 "

",
 "

",
 "

",
 " ",
 "

",
 "

",
 "

",
 ""
 ],
 "description": "Text input for FreePBX"
 },
 "FreePBX Form Toggle Input": {
 "prefix": "fpbxToggleI",
 "body": [
 "",
 "",
 "

",
 "

",
 "

",
 "

",
 " ",
 " ",
 "

",
 "

",
 " ",
 " >",
 " ",
 " >",
 " ",
 " ",
 "

",
 "

",
 "

",
 "

",
 "

",
 " ",
 "

",
 "

",
 "

",
 ""
 ],
 "description": "FreePBX Form Toggle Input"
 },
 "FreePBX Grid": {
 "prefix": "fpbxGrid",
 "body": [
 "",
 "

",
 " ",
 "  ",
 " ",
 "

",
 "

\" ",
 " data-cache=\"false\" ",
 " data-toolbar=\"#toolbar-all\" ",
 " data-maintain-selected=\"true\" ",
 " data-show-columns=\"true\" ",
 " data-show-toggle=\"true\" ",
 " data-toggle=\"table\" ",
 " data-pagination=\"true\" ",
 " data-search=\"true\" ",
 " class=\"table table-striped\">",
 "",
 "|",
 "  |",
 "  |",
 "
| --- | --- |
",
 "",
 "

"
 ],
 "description": "FreePBX Grid"
 },
 "FreePBX Backup class": {
 "prefix": "fpbxBackup",
 "body": [
 "addDirectories(\\$dirs);",
 " \\$this->addDependency('');",
 " \\$this->addConfigs(\\$configs);",
 " }",
 "}"
 ],
 "description": "FreePBX Backup class"
 },
 "FreePBX Restore class": {
 "prefix": "fpbxRestore",
 "body": [
 "namespace FreePBX\\modules\\\\${1:class};",
 "use FreePBX\\modules\\Backup as Base;",
 "class Restore Extends Base\\RestoreBase{",
 " public function runRestore(\\$restoreid){",
 " \\$configs = \\$this->getConfigs();",
 " \\$files = \\$this->getFiles();",
 " foreach(\\$configs as \\$config){",
 " //do something",
 " }",
 " foreach(\\$files as \\$file){",
 " //do something",
 " }",
 " }",
 "}"
 ],
 "description": "FreePBX Restore class"
 }
}]]>
