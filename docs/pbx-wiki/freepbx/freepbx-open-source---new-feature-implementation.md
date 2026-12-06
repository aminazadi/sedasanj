---
title: FreePBX Open Source - New Feature Implementation
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/12091409/FreePBX+Open+Source+-+New+Feature+Implementation
system: freepbx
component: FreePBX Open Source - 15 Planned Changes and Features
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

| **Module rawname** | **Commercial?** | **Backup Started** | **Backup Done** | **Legacy Backup** | **API Started** | **API Query Done** | **API Mutation Done** | **Backup Notes** | **API Notes** |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **accountcodepreserve** | **This module stores no data** | | | | | | |  |  |
| **announcement** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **areminder** | X |  |  |  |  |  |  | backup/restore dev tested |  |
| **arimanager** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **backup** |  |  |  |  |  |  |  |  |  |
| **blacklist** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **broadcast** | X |  |  |  |  |  |  |  |  |
| **bulkhandler** | **This module stores no data** | | | | | | |  |  |
| **calendar** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **callback** |  |  | **This module stores no data** |  |  |  |  | backup/restore dev tested |  |
| **callerid** | X |  |  |  |  |  |  | backup/restore dev tested |  |
| **callforward** |  |  |  |  |  |  |  | backup/restore dev tested | relies on core |
| **calllimit** | X |  |  |  |  |  |  | backup/restore dev tested | Crazy stupid database format |
| **callrecording** |  |  |  |  |  |  |  | backup/restore dev tested | relies on core |
| **callwaiting** |  |  |  |  |  |  |  | backup/restore dev tested | relies on core |
| **cdr** |  |  |  |  |  |  | **No Editable Data** | backup/restore dev tested |  |
| **cel** |  |  |  |  |  |  | **No Editable Data** | backup/restore dev tested |  |
| **certman** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **cidlookup** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **conferences** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **conferencespro** | X |  |  |  |  |  |  |  |  |
| **configedit** | **This module stores no data** | | | | | | |  |  |
| **contactmanager** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **core** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **cos** | X |  |  |  |  |  |  |  |  |
| **customappsreg** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **cxpanel** | **Third Party** | | | | | | |  |  |
| **dahdiconfig** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **dashboard** | **This module stores no data** | | | |  |  |  | --------- |  |
| **daynight** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **dictate** |  |  |  |  |  |  |  |  |  |
| **digium\_phones** | **Third Party do not work on** | | | | | | |  |  |
| **directory** |  |  | **Third Party** |  |  |  |  | backup/restore dev tested |  |
| **disa** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **donotdisturb** |  |  |  |  |  |  |  | backup/restore dev tested | relies on core |
| **dundicheck** | **This module stores no data** | | | |  |  | **This module stores no data** |  |  |
| **endpoint** | X |  |  |  |  |  |  |  |  |
| **extensionroutes** |  |  |  |  |  |  |  |  |  |
| **extensionsettings** | **This module stores no data** | | | | | | |  |  |
| **fax** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **faxpro** | X |  |  |  |  |  |  |  |  |
| **featurecodeadmin** | **Modules take care of this individually** | | | |  |  |  | --- |  |
| **filestore** |  |  |  |  |  |  |  |  |  |
| **findmefollow** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **firewall** |  |  |  |  |  |  |  |  |  |
| **framework** |  |  |  |  |  |  |  | TODO: Handle /var/www /etc legacy |  |
| **hotelwakeup** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **iaxsettings** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **infoservices** | **This module stores no data** | | | | | | |  |  |
| **ivr** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **languages** |  |  |  |  |  |  |  | backup/restore dev tested | relies on core |
| **logfiles** | **This module stores no data** | | | |  |  | **This module stores no data** |  |  |
| **manager** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **miscapps** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **miscdests** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **music** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **outroutemsg** |  |  |  |  |  |  |  |  |  |
| **paging** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **pagingpro** | X |  |  |  |  |  |  |  |  |
| **parking** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **parkpro** | **Data is stored in same table as parking** | | | |  |  |  |  |  |
| **phonebook** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **pinsets** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **pinsetspro** | X |  |  |  |  |  |  |  |  |
| **pm2** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **presencestate** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **printextensions** | **This module stores no data** | | | | | | |  |  |
| **~~queuemetrics~~** |  |  |  |  |  |  |  |  |  |
| **queueprio** | X |  |  |  |  |  |  |  |  |
| **queues** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **queuestats** | X |  |  |  |  |  |  |  |  |
| **qxact\_reports** | X |  |  |  |  |  |  |  |  |
| **recording\_report** | X |  |  |  |  |  |  |  |  |
| **recordings** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **restapps** | X |  |  |  |  |  |  |  |  |
| **restart** | **This module stores no data** | | | | | | |  |  |
| **ringgroups** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **sangomacrm** | X |  |  |  |  |  |  |  |  |
| **setcid** |  |  |  |  |  |  |  |  |  |
| **sipsettings** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **sipstation** | X |  |  |  |  |  |  |  |  |
| **sms** |  |  |  |  |  |  |  |  |  |
| **soundlang** |  |  |  |  |  |  |  |  |  |
| **superfecta** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **sysadmin** | X |  |  |  |  |  |  |  |  |
| **timeconditions** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **tts** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **ttsengines** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **ucp** | **This module stores no data** | | | |  |  |  |  |  |
| **userman** |  |  |  |  |  |  |  | backup/restore dev tested |  |
| **vmblast** | X |  |  |  |  |  |  | backup/restore dev tested |  |
| **vmnotify** | X |  |  |  |  |  |  |  |  |
| **voicemail** |  |  |  |  |  |  |  | backup/restore dev tested | relies on core |
| **voicemail\_report** | X | No data | |  |  |  |  |  |  |
| **vqplus** | X |  |  |  |  |  |  |  |  |
| **weakpasswords** | **This module stores no data** | | | |  |  | **This module stores no data** |  |  |
| **webcallback** |  |  |  |  |  |  |  |  |  |
| **webrtc** |  |  |  |  |  |  |  | backup/restore dev tested | relies on userman |
| **xmpp** |  |  |  |  |  |  |  | backup/restore dev tested | relies on userman |
| **zulu** | X |  |  |  |  |  |  |  | relies on userman |
