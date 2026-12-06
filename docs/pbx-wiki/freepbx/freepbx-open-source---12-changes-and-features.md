---
title: FreePBX Open Source - 12 Changes and Features
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10519329/FreePBX+Open+Source+-+12+Changes+and+Features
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
| **Stakeholders** | Bryan Walters Andrew Nagy Tony Lewis Rob Thomas [PL](https://wiki-legacy.freepbx.org/display/~plindheimer) |
| **Due date** | N/A |
| **Owner** | Andrew Nagy |

Officially this release has changed versioning from 2.12 to 12. The 2.x moniker is extremely outdated. Over the past few years FreePBX has seen such substantial changes that have warranted a 3.x or 4.x and it hasn't happened. We are taking this opportunity to finally move forward with calling this release 12 and moving forward from there. The days of FreePBX 2.x are now behind us.

## Overall Planned Changes

- Asterisk 12 Related Fixes

  - Allow selection between chan\_sip and chan\_pjsip (Selection in Advanced settings between the two, like conferences)

    - Re-work functionality in Trunks
    - Re-work functionality in Extensions
  - Utilize Asterisk REST Framework
  - ~~Change NoCDR to CDR\_PROP(disable) (~~<https://wiki.asterisk.org/wiki/display/AST/Asterisk+12+Function_CDR_PROP> ~~)~~
  - Update PHP AMI Manager to Spec 2.0
  - ~~Rework and adjust CEL & CDR functionality~~
  - Update parking to use res\_parking.conf now instead of features.conf
- New FreePBX Dashboard

  - Replaces System Status initial page landing.
- Asterisk Recording Interface (Now Called User Control Panel)

  - See  User Control Panel  for more information

- Module Admin

  - Bring skinning and functionality up to date
  - See Module license status directly from Module Admin
  - Block and prevent installs at the module admin level based on depends
  - Allow uploading of any kind of module archive container (tar, tar.gz, zip, bzip2)
  - Allow inputing a module archive web address into module upload and have system fetch and install
  - Change GET requests to POST (for both curl and wget)

    - Change all cURL requests to use PEST
  - Check SHA1 hash instead of MD5 (if sha1 tag exists)
  - Allow selection of release track per module
  - Allow rollback of module releases up to a certain point (5 back and in same release branch)
- CDR Reports

  - Use HTML5 [jPlayer](http://jplayer.org/) to playback audio files (Using code developed in UCP)
- Parking Lot

  - Allow [direct slot parking](http://issues.freepbx.org/browse/FREEPBX-6453). (Using Blind Transfer in Asterisk 1.8+ or Blind & Attended Transfer in Asterisk 12)
- Timeconditions

  - Allow setting a PIN to control who is allowed to override the Day/Night Settings
  - Add Ability to Invert the Day/Night BLF Button

- Voicemail

  - Allow a user to dial into voicemail and not have to provide their voicemail password if coming from the same extension
  - VmX Locator supports temporary greeting

- Core

  - Allow users to switch back to the old textbox Dial Patterns display through an advanced setting ("Enable The Old Style FreePBX Dial Patterns Textarea")

- Framework

  - Update [jQuery](http://jquery.com/) to v1.11.1 and [jQueryUI](http://jqueryui.com/) v1.10.3
  - Add [Bootstrap Front End Framework](http://getbootstrap.com/) v3.0.2
  - Support [Less](http://lesscss.org/) files
  - Rework jqueryUI buttonset to use straight CSS3 if possible for faster page loading
  - Start implementing Big Module Object
  - Module Signing
- Call Recording

  - Rewrite of Call Recording (Rob Thomas)

    - Framework
    - Core (Extensions)
    - CallRecording
    - Queues
    - DISA
    - RingGroups
    - One Touch

## List of Active Issues Planned to Be Fixed in 12.0

|  |  |  |  |  |  |  |  |  |  |  |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
|  |  |  |  |  |  |  |  |  |  |  |
| Key | Summary | T | Created | Updated | Due | Assignee | Reporter | P | Status | Resolution |

[No issues found](https://issues.freepbx.org/secure/IssueNavigator.jspa?reset=true&jqlQuery=project+%3D+FREEPBX+AND+%22Target+Release%22+%3D+%2212%22+AND+status+not+in+%28%22Closed%22%2C%22Admin+Closed%22%29+AND+type+not+in+%28%22Localization+Submission%22%2C+%22Module+Submissions%22%29+AND+%28component+is+EMPTY+OR+component+not+in+%28%22Endpoint+%28Commercial%29%22%2C+%22Endpoint+Manager+%28OSS%29%22%29%29+++++&src=confmacro) Refresh

## List of Issues Fixed in 12.0

|  |  |  |  |  |  |  |  |  |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
|  |  |  |  |  |  |  |  |  |
| Key | Summary | Created | Updated | Due | Assignee | Reporter | Status | Resolution |
| [FREEPBX-12980](https://issues.freepbx.org/browse/FREEPBX-12980?src=confmacro) | [sysadmin update not recognizing available distro updates](https://issues.freepbx.org/browse/FREEPBX-12980?src=confmacro) | 19 Aug , 2016 | 02 Mar , 2018 |  | Bryan Walters | Chris Dolese | **CLOSED** | Fixed |
| [FREEPBX-12862](https://issues.freepbx.org/browse/FREEPBX-12862?src=confmacro) | [Module core v12.0.45 page.ampusers.php missing variable](https://issues.freepbx.org/browse/FREEPBX-12862?src=confmacro) | 02 Aug , 2016 | 02 Mar , 2018 |  | Andrew Nagy | Stefan Nikolov | **CLOSED** | Duplicate |
| [FREEPBX-12840](https://issues.freepbx.org/browse/FREEPBX-12840?src=confmacro) | [False warning at top of Admin, Administrators](https://issues.freepbx.org/browse/FREEPBX-12840?src=confmacro) | 28 Jul , 2016 | 02 Mar , 2018 |  | James Finstrom | Lorne Gaetz | **CLOSED** | Fixed |
| [FREEPBX-12798](https://issues.freepbx.org/browse/FREEPBX-12798?src=confmacro) | [Unable to Add/Edit User ( Administrators )](https://issues.freepbx.org/browse/FREEPBX-12798?src=confmacro) | 18 Jul , 2016 | 02 Mar , 2018 |  | James Finstrom | Richard Q | **CLOSED** | Fixed |
| [FREEPBX-12110](https://issues.freepbx.org/browse/FREEPBX-12110?src=confmacro) | [When time conditions is uninstalled, not all tables removed](https://issues.freepbx.org/browse/FREEPBX-12110?src=confmacro) | 20 Apr , 2016 | 02 Mar , 2018 |  | James Finstrom | Lorne Gaetz | **CLOSED** | Fixed |
| [FREEPBX-11915](https://issues.freepbx.org/browse/FREEPBX-11915?src=confmacro) | [Add progress in more places](https://issues.freepbx.org/browse/FREEPBX-11915?src=confmacro) | 28 Mar , 2016 | 02 Mar , 2018 |  | Andrew Nagy | Andrew Nagy | **CLOSED** | Fixed |
| [FREEPBX-11308](https://issues.freepbx.org/browse/FREEPBX-11308?src=confmacro) | [Voicemail timestamps do not indicate AM/PM](https://issues.freepbx.org/browse/FREEPBX-11308?src=confmacro) | 13 Jan , 2016 | 02 Mar , 2018 |  | James Finstrom | Nick Simpson | **CLOSED** | Fixed |
| [FREEPBX-11261](https://issues.freepbx.org/browse/FREEPBX-11261?src=confmacro) | [Fatal Error when clicking Apply Config](https://issues.freepbx.org/browse/FREEPBX-11261?src=confmacro) | 08 Jan , 2016 | 02 Mar , 2018 |  | James Finstrom | [sdeprey@conceronetworks.com](mailto:sdeprey@conceronetworks.com) | **CLOSED** | Third Party Issue |
| [FREEPBX-11170](https://issues.freepbx.org/browse/FREEPBX-11170?src=confmacro) | [When converting extension from PJSIP to SIP, SQL Error is thrown](https://issues.freepbx.org/browse/FREEPBX-11170?src=confmacro) | 23 Dec , 2015 | 02 Mar , 2018 |  | Andrew Nagy | Nick Simpson | **CLOSED** | Fixed |
| [FREEPBX-11104](https://issues.freepbx.org/browse/FREEPBX-11104?src=confmacro) | [Call Recording Reports does not generate archives](https://issues.freepbx.org/browse/FREEPBX-11104?src=confmacro) | 17 Dec , 2015 | 02 Mar , 2018 |  | James Finstrom | Lorne Gaetz | **CLOSED** | Fixed |
| [FREEPBX-10530](https://issues.freepbx.org/browse/FREEPBX-10530?src=confmacro) | [Extensions Routing - Please add "restricted" flag](https://issues.freepbx.org/browse/FREEPBX-10530?src=confmacro) | 16 Oct , 2015 | 02 Mar , 2018 |  | Unassigned | Cassius Smith | **CLOSED** | Fixed |
| [FREEPBX-10086](https://issues.freepbx.org/browse/FREEPBX-10086?src=confmacro) | [module admin repo selection/de-selection - invalid response from server](https://issues.freepbx.org/browse/FREEPBX-10086?src=confmacro) | 27 Aug , 2015 | 02 Mar , 2018 |  | Andrew Nagy | Chris Dolese | **CLOSED** | Fixed |
| [FREEPBX-10084](https://issues.freepbx.org/browse/FREEPBX-10084?src=confmacro) | [Module gui Asterisk Sip Settings 12.0.14 (Spanish Language)](https://issues.freepbx.org/browse/FREEPBX-10084?src=confmacro) | 27 Aug , 2015 | 02 Mar , 2018 |  | Rob Thomas | Ccanovas | **CLOSED** | Fixed |
| [FREEPBX-10073](https://issues.freepbx.org/browse/FREEPBX-10073?src=confmacro) | [Fail2Ban - Missing regex in asterisk.conf filter - \*Regression\*](https://issues.freepbx.org/browse/FREEPBX-10073?src=confmacro) | 25 Aug , 2015 | 02 Mar , 2018 |  | Bryan Walters | Corrado Mella | **CLOSED** | Fixed |
| [FREEPBX-10035](https://issues.freepbx.org/browse/FREEPBX-10035?src=confmacro) | [Reload affected by expired license file](https://issues.freepbx.org/browse/FREEPBX-10035?src=confmacro) | 19 Aug , 2015 | 02 Mar , 2018 |  | Andrew Nagy | James Finstrom | **CLOSED** | Done |
| [FREEPBX-10011](https://issues.freepbx.org/browse/FREEPBX-10011?src=confmacro) | [Superfecta whocalled.us broken link](https://issues.freepbx.org/browse/FREEPBX-10011?src=confmacro) | 14 Aug , 2015 | 02 Mar , 2018 |  | James Finstrom | Michael Koenig | **CLOSED** | Fixed |
| [FREEPBX-9997](https://issues.freepbx.org/browse/FREEPBX-9997?src=confmacro) | [Typo in Fax Configuration settings](https://issues.freepbx.org/browse/FREEPBX-9997?src=confmacro) | 12 Aug , 2015 | 11 Sep , 2015 |  | James Finstrom | Sandra Fallon | **CLOSED** | Fixed |
| [FREEPBX-9852](https://issues.freepbx.org/browse/FREEPBX-9852?src=confmacro) | [Receive error email from Cron Daemon every 5 minutes](https://issues.freepbx.org/browse/FREEPBX-9852?src=confmacro) | 25 Jul , 2015 | 02 Mar , 2018 |  | Bryan Walters | John | **CLOSED** | Fixed |
| [FREEPBX-9850](https://issues.freepbx.org/browse/FREEPBX-9850?src=confmacro) | [Change inadvertantly removed limitation on invalid conference pins](https://issues.freepbx.org/browse/FREEPBX-9850?src=confmacro) | 24 Jul , 2015 | 02 Mar , 2018 |  | Andrew Nagy | tlum | **CLOSED** | Fixed |
| [FREEPBX-9802](https://issues.freepbx.org/browse/FREEPBX-9802?src=confmacro) | [fail2ban doesn`t start](https://issues.freepbx.org/browse/FREEPBX-9802?src=confmacro) | 22 Jul , 2015 | 02 Mar , 2018 |  | Rob Thomas | Korovin\_Reso | **CLOSED** | Fixed |

Showing 20 out of [313 issues](https://issues.freepbx.org/secure/IssueNavigator.jspa?reset=true&jqlQuery=project+%3D+FREEPBX+AND+fixVersion+in+%28%2212%22%29+AND+status+in+%28%22Resolved%22%2C%22Closed%22%2C%22Admin+Closed%22%29+AND+type+not+in+%28%22Localization+Submission%22%2C+%22Module+Submissions%22%29+AND+%28component+is+EMPTY+OR+component+not+in+%28%22Endpoint+%28Commercial%29%22%2C+%22Endpoint+Manager+%28OSS%29%22%29%29++++++++&src=confmacro) Refresh
