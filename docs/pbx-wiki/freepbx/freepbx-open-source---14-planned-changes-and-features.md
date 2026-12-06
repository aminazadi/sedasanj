---
title: FreePBX Open Source - 14 Planned Changes and Features
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10683369/FreePBX+Open+Source+-+14+Planned+Changes+and+Features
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
| **Status** | **DONE** |
| **Lead** | Andrew Nagy |
| **Stakeholders** | Bryan Walters Andrew Nagy Tony Lewis Rob Thomas Jason Parker James Finstrom Lorne Gaetz |
| **Due date** | 01/04/2016 (Inital), 12/09/2016 (Beta), 03/23/17 (RC1), 01/07/2017 (Stable) (***DD/MM/YYYY***) |
| **Owner** | Andrew Nagy |

## Overall Planned Changes

- **Framework**

  - PHP 5.6 support only
  - BMO Autoloading
  - Socket Library (using Requests)
  - Support utf8mb4 in mysql (<https://mathiasbynens.be/notes/mysql-utf8mb4> )
  - Split kvstore into separate tables for each module (Rob Thomas)
  - Auto Update Security releases  - OPT OUT (Bryan does not want OPT OUT) OOBE Question
  - System Upgrades through GUI (Rob Thomas)
  - Alerts, Toast, Prompts Update to [notie](https://github.com/jaredreich/notie.js) ([FREEPBX-11096](http://issues.freepbx.org/browse/FREEPBX-11096))
  - Globalize (localized) date format throughout

    - Add Date format,Timezone and Languages to Users in Usermanger
- **Calendar Module (James Finstrom) (****Calendar Module****)**

  - Allow hook-ability for other modules

    - Follow Me (Allow a Follow Me to set a time condition concept of when its on and off)
    - Time Conditions
    - Paging Pro

- **UCP**

  - Use Dashboards and Widgets to create a personalized experience (UCP Dashboard Widgets 14)
  - Rework all UCP modules to be utilized as Widgets

## List of Active Issues Planned to Be Fixed in 14.0

| **Key** | **Summary** | **T** | **Created** | **Updated** | **Due** | **Assignee** | **Reporter** | **P** | **Status** | **Resolution** |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |

[No issues found](https://issues.freepbx.org/secure/IssueNavigator.jspa?reset=true&jqlQuery=project+%3D+FREEPBX+AND+%22Target+Release%22+%3D+%2214%22+AND+status+not+in+%28%22Closed%22%2C+%22Admin+Closed%22%29+AND+type+not+in+%28%22Localization+Submission%22%2C+%22Module+Submissions%22%29+AND+%28component+is+EMPTY+OR+component+not+in+%28%22Endpoint+%28Commercial%29%22%2C+%22Endpoint+Manager+%28OSS%29%22%29%29++++++&src=confmacro) Refresh

## List of Issues Fixed in 14.0

| **Key** | **Summary** | **Created** | **Updated** | **Due** | **Assignee** | **Reporter** | **Status** | **Resolution** |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [FREEPBX-23789](https://issues.freepbx.org/browse/FREEPBX-23789?src=confmacro) | [Add Restricted, Anonymous & Private CID Check](https://issues.freepbx.org/browse/FREEPBX-23789?src=confmacro) | 19 Oct , 2022 | 21 Nov , 2022 |  | Unassigned | Itzik | **CLOSED** | Fixed |
| [FREEPBX-23318](https://issues.freepbx.org/browse/FREEPBX-23318?src=confmacro) | [DPMA-related string being written to sip\_general\_additional.conf](https://issues.freepbx.org/browse/FREEPBX-23318?src=confmacro) | 14 Feb , 2022 | 15 Feb , 2022 |  | Rahul Verma | Justin Clifford | **CLOSED** | Fixed |
| [FREEPBX-23264](https://issues.freepbx.org/browse/FREEPBX-23264?src=confmacro) | [SNG7 vulnerable version of Polkit (CVE-2021-4034)](https://issues.freepbx.org/browse/FREEPBX-23264?src=confmacro) | 26 Jan , 2022 | 04 Mar , 2022 |  | Franck Danard [X] | Lorne Gaetz | **CLOSED** | Fixed |
| [FREEPBX-22959](https://issues.freepbx.org/browse/FREEPBX-22959?src=confmacro) | [Every characters accentued are replaced with ?](https://issues.freepbx.org/browse/FREEPBX-22959?src=confmacro) | 25 Oct , 2021 | 15 Nov , 2021 |  | Franck Danard [X] | Franck Danard [X] | **CLOSED** | Fixed |
| [FREEPBX-22761](https://issues.freepbx.org/browse/FREEPBX-22761?src=confmacro) | [[REGRESSION] directed pickup and followme issue](https://issues.freepbx.org/browse/FREEPBX-22761?src=confmacro) | 24 Aug , 2021 | 09 Sep , 2021 |  | Unassigned | Kristopher Kolpin | **CLOSED** | No Feedback |
| [FREEPBX-22635](https://issues.freepbx.org/browse/FREEPBX-22635?src=confmacro) | [Auto select the directory if there is only one](https://issues.freepbx.org/browse/FREEPBX-22635?src=confmacro) | 12 Jul , 2021 | 08 Sep , 2021 |  | Unassigned | Jared Busch | **CLOSED** | Fixed |
| [FREEPBX-22606](https://issues.freepbx.org/browse/FREEPBX-22606?src=confmacro) | [Freepbx 14.0 - UCP Recordings playback stops with error](https://issues.freepbx.org/browse/FREEPBX-22606?src=confmacro) | 30 Jun , 2021 | 24 Aug , 2021 |  | Akbar Khan | Kapil Gupta | **CLOSED** | Fixed |
| [FREEPBX-22483](https://issues.freepbx.org/browse/FREEPBX-22483?src=confmacro) | [https://community.freepbx.org/t/confirm-call-bug-ringroup-with-confirm-call-to-extension-with-follow-me-call-is-no-longer-available/73043/16](https://issues.freepbx.org/browse/FREEPBX-22483?src=confmacro) | 26 Apr , 2021 | 10 May , 2021 |  | Philip Joseph | Com Tech | **CLOSED** | Fixed |
| [FREEPBX-22314](https://issues.freepbx.org/browse/FREEPBX-22314?src=confmacro) | [CID Superfecta suppress accented characters](https://issues.freepbx.org/browse/FREEPBX-22314?src=confmacro) | 23 Feb , 2021 | 11 Nov , 2021 |  | Franck Danard [X] | tsunami | **CLOSED** | Duplicate |
| [FREEPBX-22227](https://issues.freepbx.org/browse/FREEPBX-22227?src=confmacro) | [CVE-2021-3156 sudo vulnerability](https://issues.freepbx.org/browse/FREEPBX-22227?src=confmacro) | 28 Jan , 2021 | 24 Mar , 2022 |  | Leonardo Lang | Lorne Gaetz | **CLOSED** | Fixed |
| [FREEPBX-22212](https://issues.freepbx.org/browse/FREEPBX-22212?src=confmacro) | [Migration of Sangoma D70 phones to new EPM module fails](https://issues.freepbx.org/browse/FREEPBX-22212?src=confmacro) | 24 Jan , 2021 | 14 Oct , 2022 |  | Unassigned | chuckjuhl | **CLOSED** | Fixed |
| [FREEPBX-22196](https://issues.freepbx.org/browse/FREEPBX-22196?src=confmacro) | [SIP device with a lot of BLFs can trigger a responsive firewall block](https://issues.freepbx.org/browse/FREEPBX-22196?src=confmacro) | 14 Jan , 2021 | 06 Jul , 2021 |  | Kapil Gupta | Lorne Gaetz | **CLOSED** | Fixed |
| [FREEPBX-22195](https://issues.freepbx.org/browse/FREEPBX-22195?src=confmacro) | [incorrect speed display should be kB/s14](https://issues.freepbx.org/browse/FREEPBX-22195?src=confmacro) | 19 Jan , 2021 | 11 Feb , 2021 |  | Franck Danard [X] | nobby6 | **CLOSED** | Fixed |
| [FREEPBX-22122](https://issues.freepbx.org/browse/FREEPBX-22122?src=confmacro) | [Recent move of Intrusion Detection, causes false failure on dashboard](https://issues.freepbx.org/browse/FREEPBX-22122?src=confmacro) | 21 Dec , 2020 | 08 Feb , 2021 |  | Franck Danard [X] | kristiandg | **CLOSED** | Fixed |
| [FREEPBX-22064](https://issues.freepbx.org/browse/FREEPBX-22064?src=confmacro) | [CEL widget of another user in UCP](https://issues.freepbx.org/browse/FREEPBX-22064?src=confmacro) | 30 Nov , 2020 | 01 Mar , 2021 |  | Philip Joseph | Philip Young | **CLOSED** | Fixed |
| [FREEPBX-22058](https://issues.freepbx.org/browse/FREEPBX-22058?src=confmacro) | [[BC-Break][TimeGroup] Empty time in timegroup](https://issues.freepbx.org/browse/FREEPBX-22058?src=confmacro) | 27 Nov , 2020 | 10 Dec , 2020 |  | Philip Joseph | Boris Morel | **CLOSED** | Fixed |
| [FREEPBX-21989](https://issues.freepbx.org/browse/FREEPBX-21989?src=confmacro) | [firewall automatically puts any host in /etc/hosts to trusted zone](https://issues.freepbx.org/browse/FREEPBX-21989?src=confmacro) | 31 Oct , 2020 | 24 Nov , 2020 |  | Franck Danard [X] | nielsen | **CLOSED** | Fixed |
| [FREEPBX-21962](https://issues.freepbx.org/browse/FREEPBX-21962?src=confmacro) | [Add Asterisk 18 support to asterisk-version-switch](https://issues.freepbx.org/browse/FREEPBX-21962?src=confmacro) | 20 Oct , 2020 | 05 Jan , 2021 |  | Kapil Gupta | Lorne Gaetz | **CLOSED** | Fixed |
| [FREEPBX-21952](https://issues.freepbx.org/browse/FREEPBX-21952?src=confmacro) | [Update comment note for from-pstn-custom](https://issues.freepbx.org/browse/FREEPBX-21952?src=confmacro) | 17 Oct , 2020 | 06 Nov , 2020 |  | Vivek Mishra [X] | Lorne Gaetz | **CLOSED** | Fixed |
| [FREEPBX-21902](https://issues.freepbx.org/browse/FREEPBX-21902?src=confmacro) | [When removing a directory from the userman module, its configuration data is not removed from the kvstore tables](https://issues.freepbx.org/browse/FREEPBX-21902?src=confmacro) | 28 Sep , 2020 | 15 Oct , 2020 |  | Unassigned | VSC55 | **CLOSED** | Fixed |

Showing 20 out of [807 issues](https://issues.freepbx.org/secure/IssueNavigator.jspa?reset=true&jqlQuery=project+%3D+FREEPBX+AND+fixVersion+in+%28%2214%22%29+AND+status+in+%28%22Resolved%22%2C%22Closed%22%2C%22Admin+Closed%22%29+AND+type+not+in+%28%22Localization+Submission%22%2C+%22Module+Submissions%22%29+AND+%28component+is+EMPTY+OR+component+not+in+%28%22Endpoint+%28Commercial%29%22%2C+%22Endpoint+Manager+%28OSS%29%22%29%29+++++++++&src=confmacro) Refresh
