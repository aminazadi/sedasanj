---
title: FreePBX Open Source - Utilities Library
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10617389/FreePBX+Open+Source+-+Utilities+Library
system: freepbx
component: FreePBX Open Source - FreePBX Development
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

Under **/var/www/html/admin/libraries**/**utility.functions.php** , we've got some methods useful they can be used any times.

| **function** | **Description** |
| --- | --- |
| \_bootstrap\_parse\_hooks() | Helper function to laod hooks for bootstrap\_include\_hooks() |
| astdb\_get($exclude = array()) | None |
| astdb\_put($astdb, $exclude = array()) | None |
| bootstrap\_include\_hooks($hook\_type, $module) | Run bootstrap hooks as provided by module.xml We currently support hooking at two points: before modules are loaded and after modules are loaded Before we load ANY modules, we will include all "all\_mods" hooks Before we load an indevidual module, we will load there specifc hook |
| bytes2string($size) | Returns a rounded string representation of a byte size |
| check\_reload\_needed($implicit\_grant=false) | Check to see if Apply Changes/Need Reload flag has been set |
| checkFreeSpace($allowedSpace) | None |
| compress\_framework\_css() | None |
| d($var, $tags = null) | None |
| dbug() | FreePBX Debugging function |
| dbug\_printtree($dir, $indent = "\t") | Prints an array as a "tree" of data |
| dbug\_write($txt, $check = false) | None |
| dbugcalltrace() | None |
| die\_freepbx($text, $extended\_text="", $type="FATAL") | Throw FreePBX DIE Message |
| download\_file($file, $name = '', $type = '', $force\_download = false) | Downloads a file to the browser (i.e. sends the file to the browser) |
| edit\_crontab($remove = '', $add = '') | function edit crontab short Add/removes stuff rom conrtab long Use this function to programmatically add/remove data from the crontab will always run as the asterisk user |
| error($text,$log=true) | None |
| fatal($text,$log=true) | None |
| file\_get\_contents\_url($file\_url) | like file\_get\_contents designed to work with url only, will try wget if fails or if MODULEADMINWGET set to true. If it detects failure, will set MODULEADMINWGET to true for future improvements. |
| fpbx\_ami\_update($user=false, $pass=false, $writetimeout = false) | Update AMI credentials in manager.conf |
| fpbx\_pdfinfo($pdf) | Get data from a pdf file. Requires pdfinfo |
| fpbx\_which($app) | Returns the absolute path to a system application |
| freepbx\_debug($string, $option='', $filename='') | Log a debug message to a debug file (Depreciated) |
| freepbx\_error\_handler($errno, $errstr, $errfile, $errline,  $errcontext) | <http://php.net/manual/en/function.set-error-handler.php> |
| freepbx\_filesize($file) | Return semi-accurate filesize for files |
| freepbx\_filetype($file) | Check filetype of files |
| freepbx\_log($level, $message) | FreePBX Logging facility to FILE or syslog |
| freepbx\_log\_security($txt) | Log a message to the freepbx security file |
| freepbxGetSanitizedRequest($definition = FILTER\_SANITIZE\_STRING, $add\_empty = true) | Use filter\_input\_array The filter extension is enabled by default as of PHP 5.2.0. To disable the filter extension, use --disable-filter . Before PHP 5.2 an experimental PECL extension was used, however, the PECL version is no longer recommended or updated. |
| generate\_message\_banner($message,$type='info',$details=array(),$link='',$closeable = false) | Generate Message Banner(s) |
| get\_framework\_version($cached=true) | Get the FreePBX/Framework Version (Depreciated in favor of getversion) |
| getCpuCount() | None |
| getSystemMemInfo() | None |
| getversion($cached=true) | Get the FreePBX/Framework Version |
| IsAsteriskSupported($version) | None |
| json\_print\_pretty($json, $indent = "\t") | this function can print a json object in a "pretty" |
| needreload() | Tell the user we need to apply changes and reload Asterisk |
| out($text,$log=true) | None |
| outn($text,$log=true) | None |
| rrmdir($dir) | Recursively remove a directory |
| sanitize\_outbound\_callerid($cid) | None |
| scandirr($dir, $absolute = false) | Function scandirr scans a directory just like scandir(), only recursively returns a hierarchical array representing the directory structure |
| string2bytes($str, $type = '') | Returns a rounded byte size representation of a string |
| varsub($string, $del = '$') | do variable substitution |
| version\_compare\_freepbx($version1, $version2, $op = null) | version\_compare that works with FreePBX version numbers |
| version\_min($origin, $list) | None |
