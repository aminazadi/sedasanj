---
title: FreePBX Open Source - 13 Changes and Features
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10420897/FreePBX+Open+Source+-+13+Changes+and+Features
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
| **Status** | **COMPLETED** |
| **Lead** | Andrew Nagy |
| **Stakeholders** | Bryan Walters Andrew Nagy Tony Lewis Rob Thomas Jason Parker PL United States James Finstrom |
| **Due date** | N/A |
| **Owner** | Tony Lewis |

## Overall Planned Changes

- Framework

  - Rewrite the installer (Andrew Nagy and Jason Parker)
  - Self Signing GPG
  - Restructure Nav Bar
  - Retire usage of PearDB and in it's place use PDO (Tracking Branch) (Andrew Nagy)
  - Use Bootstrap Front End to standardize the layout format of FreePBX (James Finstrom)

    - Extend rnav to full length and adjust width [FREEPBX-7224](http://issues.freepbx.org/browse/FREEPBX-7224)[FREEPBX-5718](http://issues.freepbx.org/browse/FREEPBX-5718) (James Finstrom)
    - See Visual Changes Tracker
  - Nav Bar uses Bootstrap (Bryan Walters)

    - Add search text (Rob Thomas)
  - Floating "Save" and "Delete" (Action Bar) (Bryan Walters)

    - Go through all modules to make the appropriate changes for the action bar (James Finstrom)
  - Rework amportal using console (James Finstrom)

    - Make modular
    - CLI Module Admin improvements

      - Allow package lists example: amportal a ma install package1 package2
  - Migrate database to UTF8 ([FREEPBX-8057](http://issues.freepbx.org/browse/FREEPBX-8057)), ~~InnoDB~~ as well (Andrew Nagy and Jason Parker)
  - Auto Heal Key Value store and others (Rob Thomas)
  - Add 'simple extension create' (Andrew Nagy)
  - Improve reload speeds. (2,500 Extensions went from 15 minutes to 4)
  - Module vetting. Allow usage of "EDGE" track vs "STABLE" track. Changeable in the GUI
- Core

- Rework internals so that they don't overwrite $\_REQUEST and allow external calls to create a device, this applies to trunks,routes and extensions (users + devices) (Andrew Nagy)

  - Rework current component to be more modern, support tabs and use html bootstrap (Andrew Nagy)

- Certificate Manager

  - TLS and DTLS Support (Andrew Nagy and Rob Thomas)

    - Letsencrypt support
    - Self Signed Support
    - Upload Support
    - Automatically check expire dates and warn or update
    - central place to select a certificate as the default
    - UCP Node, WebRTC, Asterisk support
- Contact Manager

- Speed Dials

  - Contact Images

    - Gravatar Images

- Paging

- Allow Multicast Paging ([Asterisk Wiki Link](https://wiki.asterisk.org/wiki/display/AST/New+in+1.8#Newin1.8-MulticastRTPSupport)) (Rob Thomas)

- Reporting

  - CEL integration and Reporting To CDR reports or independent module ([FREEPBX-5779](http://issues.freepbx.org/browse/FREEPBX-5779)) (Jason Parker)
  - CEL Diagnostic reports (Call trace report) (Jason Parker)
- Bulk Handler

  - Global Bulk Handler any module can plug into
  - Initially support for the following modules

    - Extensions
    - DIDs
    - User Management
- Multi Language Sound Prompt Manager

  - Allow installing other core sound files from the GUI
- Music on Hold

  - Rework and redesign functionality of this module using HTML5
  - Allow uploading most formats and convert on upload to wav
- System Recordings

  - Rework and redesign functionality of this module using HTML5
  - Allow recording from page
  - Multiple Language support

## List of Active Issues Planned to Be Fixed in 13.0

|  |  |  |  |  |  |  |  |  |  |  |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
|  |  |  |  |  |  |  |  |  |  |  |
| Key | Summary | T | Created | Updated | Due | Assignee | Reporter | P | Status | Resolution |

[No issues found](https://issues.freepbx.org/secure/IssueNavigator.jspa?reset=true&jqlQuery=project+%3D+FREEPBX+AND+%22Target+Release%22+%3D+%2213%22+AND+status+not+in+%28%22Closed%22%2C+%22Admin+Closed%22%2C+%22Published%22%29+AND+type+not+in+%28%22Localization+Submission%22%2C+%22Module+Submissions%22%29+AND+%28component+is+EMPTY+OR+component+not+in+%28%22Endpoint+%28Commercial%29%22%2C+%22Endpoint+Manager+%28OSS%29%22%29%29+++++++&src=confmacro) Refresh

## List of Issues Fixed in 13.0

| **Key** | **Summary** | **T** | **Created** | **Updated** | **Due** | **Assignee** | **Reporter** | **P** | **Status** | **Resolution** |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [FREEPBX-22911](https://issues.freepbx.org/browse/FREEPBX-22911?src=confmacro) | [Missing res\_digium\_phone\_public rpm for Sangoma phone module](https://issues.freepbx.org/browse/FREEPBX-22911?src=confmacro) |  | 06 Oct , 2021 | 23 Nov , 2021 |  | Rahul Verma | Santhosh M |  | **CLOSED** | Fixed |
| [FREEPBX-22740](https://issues.freepbx.org/browse/FREEPBX-22740?src=confmacro) | [Parked calls are dropped instead of ringing back user that parked the call](https://issues.freepbx.org/browse/FREEPBX-22740?src=confmacro) |  | 13 Aug , 2021 | 12 Oct , 2021 |  | Unassigned | Doug Kuhns |  | **CLOSED** | Fixed |
| [FREEPBX-21902](https://issues.freepbx.org/browse/FREEPBX-21902?src=confmacro) | [When removing a directory from the userman module, its configuration data is not removed from the kvstore tables](https://issues.freepbx.org/browse/FREEPBX-21902?src=confmacro) |  | 28 Sep , 2020 | 15 Oct , 2020 |  | Unassigned | VSC55 |  | **CLOSED** | Fixed |
| [FREEPBX-21597](https://issues.freepbx.org/browse/FREEPBX-21597?src=confmacro) | [Certman LE Gui frozen](https://issues.freepbx.org/browse/FREEPBX-21597?src=confmacro) |  | 16 Jun , 2020 | 02 Sep , 2020 |  | Franck Danard [X] | Franck Danard [X] |  | **CLOSED** | Fixed |
| [FREEPBX-21593](https://issues.freepbx.org/browse/FREEPBX-21593?src=confmacro) | [PHP7.3+CustomContext](https://issues.freepbx.org/browse/FREEPBX-21593?src=confmacro) |  | 13 Jun , 2020 | 14 Mar , 2022 |  | Kapil Gupta | Astashov\_Alexey |  | **CLOSED** | Fixed |
| [FREEPBX-21581](https://issues.freepbx.org/browse/FREEPBX-21581?src=confmacro) | [Whoops\Exception\ErrorException Call to a member function setConfig() on null](https://issues.freepbx.org/browse/FREEPBX-21581?src=confmacro) |  | 09 Jun , 2020 | 17 Jun , 2020 |  | Franck Danard [X] | jerrm |  | **CLOSED** | Fixed |
| [FREEPBX-21565](https://issues.freepbx.org/browse/FREEPBX-21565?src=confmacro) | [Call confirm does not work since updates](https://issues.freepbx.org/browse/FREEPBX-21565?src=confmacro) |  | 05 Jun , 2020 | 24 Jun , 2020 |  | Mohit Mishra | Ian Plain |  | **CLOSED** | Fixed |
| [FREEPBX-21474](https://issues.freepbx.org/browse/FREEPBX-21474?src=confmacro) | [resize container height does not work](https://issues.freepbx.org/browse/FREEPBX-21474?src=confmacro) |  | 30 Apr , 2020 | 08 May , 2020 |  | Unassigned | VSC55 |  | **CLOSED** | Fixed |
| [FREEPBX-21437](https://issues.freepbx.org/browse/FREEPBX-21437?src=confmacro) | [High CPU with email notifications for Outbound Routes](https://issues.freepbx.org/browse/FREEPBX-21437?src=confmacro) |  | 21 Apr , 2020 | 27 Apr , 2020 |  | Walter Moon | sr377 |  | **CLOSED** | Fixed |
| [FREEPBX-21382](https://issues.freepbx.org/browse/FREEPBX-21382?src=confmacro) | [Alert-Info header unconfigurably passed through to trunk when forwarding](https://issues.freepbx.org/browse/FREEPBX-21382?src=confmacro) |  | 06 Apr , 2020 | 13 May , 2020 |  | Franck Danard [X] | Andrew Siplas |  | **CLOSED** | Fixed |
| [FREEPBX-21227](https://issues.freepbx.org/browse/FREEPBX-21227?src=confmacro) | [Remove Feature Code Admin -> Contact Mgr Speeddial as destination](https://issues.freepbx.org/browse/FREEPBX-21227?src=confmacro) |  | 26 Feb , 2020 | 29 Jan , 2021 |  | Philip Joseph | Lorne Gaetz |  | **CLOSED** | Fixed |
| [FREEPBX-20783](https://issues.freepbx.org/browse/FREEPBX-20783?src=confmacro) | [Pest\_Curl\_Exec Failed connect to push2.schmoozecom.com:443; No route to host](https://issues.freepbx.org/browse/FREEPBX-20783?src=confmacro) |  | 15 Nov , 2019 | 18 Nov , 2019 |  | Franck Danard [X] | Dinesh Duraisamy [X] |  | **CLOSED** | Fixed |
| [FREEPBX-20719](https://issues.freepbx.org/browse/FREEPBX-20719?src=confmacro) | [Let's Encrypt ACMEv1 no longer working as of NOV 8 2019 - Breaking LE Cert Creation and Renewal](https://issues.freepbx.org/browse/FREEPBX-20719?src=confmacro) |  | 02 Nov , 2019 | 10 Jan , 2020 |  | Philip Joseph | Brian Martin |  | **CLOSED** | Fixed |
| [FREEPBX-20634](https://issues.freepbx.org/browse/FREEPBX-20634?src=confmacro) | [Dynamic Agents with comma character in name show as (Invalid) in queues](https://issues.freepbx.org/browse/FREEPBX-20634?src=confmacro) |  | 11 Oct , 2019 | 22 Oct , 2019 |  | Franck Danard [X] | Lorne Gaetz |  | **CLOSED** | Fixed |
| [FREEPBX-20557](https://issues.freepbx.org/browse/FREEPBX-20557?src=confmacro) | [XSS in Superfecta.class.php](https://issues.freepbx.org/browse/FREEPBX-20557?src=confmacro) |  | 14 Sep , 2019 | 12 Nov , 2021 |  | Franck Danard [X] | respect |  | **CLOSED** | Fixed |
| [FREEPBX-20263](https://issues.freepbx.org/browse/FREEPBX-20263?src=confmacro) | [Some bugs happen with Oracle Connector](https://issues.freepbx.org/browse/FREEPBX-20263?src=confmacro) |  | 17 Jul , 2019 | 05 Jan , 2021 |  | Franck Danard [X] | Franck Danard [X] |  | **CLOSED** | Fixed |
| [FREEPBX-20123](https://issues.freepbx.org/browse/FREEPBX-20123?src=confmacro) | [Misc destination module not working correctly](https://issues.freepbx.org/browse/FREEPBX-20123?src=confmacro) |  | 11 Jun , 2019 | 27 Jun , 2019 |  | Franck Danard [X] | mdKing |  | **CLOSED** | Fixed |
| [FREEPBX-19982](https://issues.freepbx.org/browse/FREEPBX-19982?src=confmacro) | [Problems with enabling "Append Hostname" in Logfile Settings](https://issues.freepbx.org/browse/FREEPBX-19982?src=confmacro) |  | 17 May , 2019 | 23 May , 2019 |  | Franck Danard [X] | Lorne Gaetz |  | **CLOSED** | Fixed |
| [FREEPBX-19957](https://issues.freepbx.org/browse/FREEPBX-19957?src=confmacro) | [Need to add return option to Directories under IVR module.](https://issues.freepbx.org/browse/FREEPBX-19957?src=confmacro) |  | 10 May , 2019 | 09 Sep , 2019 |  | Franck Danard [X] | Sandesh Prakash [X] |  | **CLOSED** | Fixed |
| [FREEPBX-19953](https://issues.freepbx.org/browse/FREEPBX-19953?src=confmacro) | [Editing the language code of the custom language is not updating in the backend.](https://issues.freepbx.org/browse/FREEPBX-19953?src=confmacro) |  | 09 May , 2019 | 17 May , 2019 |  | Philip Joseph | Sandesh Prakash [X] |  | **CLOSED** | Fixed |

Showing 20 out of [2200 issues](https://issues.freepbx.org/secure/IssueNavigator.jspa?reset=true&jqlQuery=project+%3D+FREEPBX+AND+fixVersion+in+%28%2213%22%29+AND+status+in+%28%22Resolved%22%2C%22Closed%22%2C%22Admin+Closed%22%29+AND+type+not+in+%28%22Localization+Submission%22%2C+%22Module+Submissions%22%29+AND+%28component+is+EMPTY+OR+component+not+in+%28%22Endpoint+%28Commercial%29%22%2C+%22Endpoint+Manager+%28OSS%29%22%29%29+++++++++&src=confmacro) Refresh
