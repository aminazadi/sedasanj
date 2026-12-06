---
title: FreePBX Open Source - 15 Planned Changes and Features
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10617548/FreePBX+Open+Source+-+15+Planned+Changes+and+Features
system: freepbx
component: FreePBX Open Source - Roadmap
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

|  |  |
| --- | --- |
| **Status** | **IN PROGRESS** |
| **Lead** | Andrew Nagy |
| **Stakeholders** | Bryan Walters Andrew Nagy Tony Lewis Rob Thomas Jason Parker PL James Finstrom |
| **Due date** | 1/10/2017 (Beta), 7/31/2018 (Stable) (***DD/MM/YYYY***) |
| **Owner** | Andrew Nagy |

## Overall Planned Changes

- RestAPI

  - Utilize GraphQL API: FreePBX GraphQL API
- Core

  - Template Group for Extension(s)
- **Filesystem Module**

  - Create a filesystem module: BMO Filesystem
- **Framework**

  - Modernize Asterisk Manager (See the work from Andrew Nagy)
  - Refactor retrieve\_conf (move to symfony)
  - PHP 7.x support
- **Backup**

- Utilize Filesystem module

  - BMO Backup/Restore implementation: Backup Refactor

- **~~CallerID~~**

  - ~~absorb superfecta into FreePBX CID module~~
- ~~Blacklist/Whitelist~~

  - ~~Regular Expression and CID Name Blocking (~~[~~FREEPBX-6769~~](http://issues.freepbx.org/browse/FREEPBX-6796)~~)~~
  - ~~Lookup sources (astdb alternatives)~~
  - ~~Allow or Deny~~
  - ~~UCP~~

- Contact Manager

- Allow UCP to upload contacts with export and import.

  - Do this through API

- **Asterisk Adjustments**

  - Attempt to change some or all Macros to gosub (<https://wiki.asterisk.org/wiki/display/AST/Asterisk+12+Application_Gosub> )  [~~FREEPBX-5344~~](https://issues.freepbx.org/browse/FREEPBX-5344) - Application Macro is deprecated in Asterisk since 1.6 **CLOSED**
- Visual Design

  - Simplify bootnav buttons [FREEPBX-15232](https://issues.freepbx.org/browse/FREEPBX-15232)

## List of Active Issues Planned to Be Fixed in 15.0

| **Key** | **Summary** | **T** | **Created** | **Updated** | **Due** | **Assignee** | **Reporter** | **P** | **Status** | **Resolution** |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |

[No issues found](https://issues.freepbx.org/secure/IssueNavigator.jspa?reset=true&jqlQuery=project+%3D+FREEPBX+AND+%22Target+Release%22+%3D+%2215%22+AND+status+not+in+%28%22Closed%22%2C%22Admin+Closed%22%29+AND+type+not+in+%28%22Localization+Submission%22%2C+%22Module+Submissions%22%29+AND+%28component+is+EMPTY+OR+component+not+in+%28%22Endpoint+%28Commercial%29%22%2C+%22Endpoint+Manager+%28OSS%29%22%29%29++++++&src=confmacro) Refresh

## List of Issues Fixed in 15.0

| **Key** | **Summary** | **Created** | **Updated** | **Due** | **Assignee** | **Reporter** | **Status** | **Resolution** |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [FREEPBX-24353](https://issues.freepbx.org/browse/FREEPBX-24353?src=confmacro) | [Replicate\_cdr DB table](https://issues.freepbx.org/browse/FREEPBX-24353?src=confmacro) | 21 Aug , 2023 | 06 Oct , 2023 |  | Philip Joseph | Kapil Gupta | **RESOLVED** | Fixed |
| [FREEPBX-24334](https://issues.freepbx.org/browse/FREEPBX-24334?src=confmacro) | [Sysadmin - Error Undefined index: callaccounting](https://issues.freepbx.org/browse/FREEPBX-24334?src=confmacro) | 10 Aug , 2023 | 25 Aug , 2023 |  | Unassigned | VSC55 | **CLOSED** | Fixed |
| [FREEPBX-24284](https://issues.freepbx.org/browse/FREEPBX-24284?src=confmacro) | [Variable name typo in PJSIP.class.php](https://issues.freepbx.org/browse/FREEPBX-24284?src=confmacro) | 10 Jul , 2023 | 20 Jul , 2023 |  | Unassigned | Wootty | **CLOSED** | Fixed |
| [FREEPBX-24212](https://issues.freepbx.org/browse/FREEPBX-24212?src=confmacro) | [FreePBX Outlook OAuth Calendar does not allow more than 2month worth of events](https://issues.freepbx.org/browse/FREEPBX-24212?src=confmacro) | 25 May , 2023 | 22 Jun , 2023 |  | Akarsh MR | United Kingdom | **RESOLVED** | Fixed |
| [FREEPBX-24211](https://issues.freepbx.org/browse/FREEPBX-24211?src=confmacro) | [FreePBX Outlook Calendar does not allow editing of recurring events](https://issues.freepbx.org/browse/FREEPBX-24211?src=confmacro) | 25 May , 2023 | 22 Jun , 2023 |  | Akarsh MR | United Kingdom | **RESOLVED** | Fixed |
| [FREEPBX-24071](https://issues.freepbx.org/browse/FREEPBX-24071?src=confmacro) | [FreePBX sysadmin Time zone and server time shows not matching](https://issues.freepbx.org/browse/FREEPBX-24071?src=confmacro) | 13 Mar , 2023 | 05 Apr , 2023 |  | Prasanth Mohan | Santhosh M | **CLOSED** | Fixed |
| [FREEPBX-24044](https://issues.freepbx.org/browse/FREEPBX-24044?src=confmacro) | [PDOException SQLSTATE[42000]: Syntax error or access violation: 1064 You have an error in your SQL syntax; check the manual that corresponds to your MariaDB server version for the right syntax to use near '1' LIMIT 1' at line 1](https://issues.freepbx.org/browse/FREEPBX-24044?src=confmacro) | 28 Feb , 2023 | 17 Mar , 2023 |  | Megha BM | Derek W | **CLOSED** | Fixed |
| [FREEPBX-23887](https://issues.freepbx.org/browse/FREEPBX-23887?src=confmacro) | [Update regex for Superfecta Can411](https://issues.freepbx.org/browse/FREEPBX-23887?src=confmacro) | 04 Dec , 2022 | 03 May , 2023 |  | Lorne Gaetz | Lorne Gaetz | **CLOSED** | Fixed |
| [FREEPBX-23814](https://issues.freepbx.org/browse/FREEPBX-23814?src=confmacro) | [Error updating user info in user manager](https://issues.freepbx.org/browse/FREEPBX-23814?src=confmacro) | 09 Nov , 2022 | 15 Nov , 2022 |  | Philip Joseph | Girish Mani | **CLOSED** | Fixed |
| [FREEPBX-23697](https://issues.freepbx.org/browse/FREEPBX-23697?src=confmacro) | [Outbound Routes Caller ID Field Length](https://issues.freepbx.org/browse/FREEPBX-23697?src=confmacro) | 01 Sep , 2022 | 13 Sep , 2022 |  | Unassigned | Itzik | **CLOSED** | Fixed |
| [FREEPBX-23693](https://issues.freepbx.org/browse/FREEPBX-23693?src=confmacro) | [Custom Directory Pattern Dialing](https://issues.freepbx.org/browse/FREEPBX-23693?src=confmacro) | 30 Aug , 2022 | 14 Sep , 2022 |  | Unassigned | Itzik | **CLOSED** | Fixed |
| [FREEPBX-23615](https://issues.freepbx.org/browse/FREEPBX-23615?src=confmacro) | [Not restoring RG's Fixed caller ID settings](https://issues.freepbx.org/browse/FREEPBX-23615?src=confmacro) | 08 Jul , 2022 | 28 Jul , 2022 |  | Akarsh MR | Santiago Pioli | **CLOSED** | Fixed |
| [FREEPBX-23599](https://issues.freepbx.org/browse/FREEPBX-23599?src=confmacro) | [Request to add new GraphQL methods](https://issues.freepbx.org/browse/FREEPBX-23599?src=confmacro) | 11 Jul , 2022 | 30 Aug , 2022 |  | Akarsh MR | Lorne Gaetz | **CLOSED** | Fixed |
| [FREEPBX-23552](https://issues.freepbx.org/browse/FREEPBX-23552?src=confmacro) | [Backup - backupsingle and restoresingle](https://issues.freepbx.org/browse/FREEPBX-23552?src=confmacro) | 13 Jun , 2022 | 16 Jun , 2022 |  | Prasanth Mohan | Itzik | **CLOSED** | Fixed |
| [FREEPBX-23544](https://issues.freepbx.org/browse/FREEPBX-23544?src=confmacro) | [CDR search criteria not honoring date range](https://issues.freepbx.org/browse/FREEPBX-23544?src=confmacro) | 07 Jun , 2022 | 10 Jun , 2022 |  | Akarsh MR | Hugo A. Gaibor | **CLOSED** | Fixed |
| [FREEPBX-23498](https://issues.freepbx.org/browse/FREEPBX-23498?src=confmacro) | [Typo in core/page.advancedsettings.php](https://issues.freepbx.org/browse/FREEPBX-23498?src=confmacro) | 09 May , 2022 | 11 May , 2022 |  | Unassigned | alsamixer | **CLOSED** | Fixed |
| [FREEPBX-23481](https://issues.freepbx.org/browse/FREEPBX-23481?src=confmacro) | [fclose() expects parameter 1 to be resource, bool given File:/var/www/html/admin/libraries/php-asmanager.php:495](https://issues.freepbx.org/browse/FREEPBX-23481?src=confmacro) | 23 Sep , 2021 | 16 Jun , 2022 |  | Akarsh MR | Sowjanya N [X] | **CLOSED** | Fixed |
| [FREEPBX-23468](https://issues.freepbx.org/browse/FREEPBX-23468?src=confmacro) | [Display Dashboard notification if system is configured using meetme](https://issues.freepbx.org/browse/FREEPBX-23468?src=confmacro) | 21 Apr , 2022 | 25 May , 2022 |  | Akarsh MR | Lorne Gaetz | **CLOSED** | Fixed |
| [FREEPBX-23463](https://issues.freepbx.org/browse/FREEPBX-23463?src=confmacro) | [[Pest\_Curl\_Exec] Failed connect to 127.0.0.1:6001; Connection refused error on sangomartapi](https://issues.freepbx.org/browse/FREEPBX-23463?src=confmacro) | 20 Apr , 2022 | 26 Apr , 2022 |  | Prashob K | Sharath OM | **CLOSED** | Duplicate |
| [FREEPBX-23450](https://issues.freepbx.org/browse/FREEPBX-23450?src=confmacro) | [Unable to generate system recording in ulaw format](https://issues.freepbx.org/browse/FREEPBX-23450?src=confmacro) | 15 Apr , 2022 | 21 Dec , 2022 |  | Akarsh MR | Lorne Gaetz | **CLOSED** | Fixed |

Showing 20 out of [679 issues](https://issues.freepbx.org/secure/IssueNavigator.jspa?reset=true&jqlQuery=project+%3D+FREEPBX+AND+fixVersion+in+%28%2215%22%29+AND+status+in+%28%22Resolved%22%2C%22Closed%22%2C%22Admin+Closed%22%29+AND+type+not+in+%28%22Localization+Submission%22%2C+%22Module+Submissions%22%29+AND+%28component+is+EMPTY+OR+component+not+in+%28%22Endpoint+%28Commercial%29%22%2C+%22Endpoint+Manager+%28OSS%29%22%29%29++++++++++&src=confmacro) Refresh
