---
title: "SedaSanj Relevant Knowledge Index (AI-Optimized)"
source: "docs/pbx-wiki/SEDASANJ-INDEX.md"
system: "shared"
component: "index"
version: "all"
kind: "reference"
tags: [sedasanj, index, recording, ami, ari, pjsip, cdr, cel, freepbx, issabel]
last_verified: "2026-12-06"
---

# SedaSanj Relevant Knowledge Index (AI-Optimized)

**Purpose:** Minimal-token lookup table of the most relevant PBX documentation for
SedaSanj development (recording upload module for FreePBX/Asterisk/Issabel).
**Primary reference version:** Asterisk 20 (LTS; most common with FreePBX 16).
Equivalent pages exist under `Asterisk_21..24` / `Certified-*` if needed.
**Base path:** `docs/pbx-wiki/` (all paths below are relative to this dir).
**How to use:** Read ONLY the specific file(s) needed; do not load whole folders.

---

[VoIP feature matrix and remediation status](../plans/voip-remediation-status.md)

## 1. Recording (core)

- **MixMonitor (dialplan app)** — `asterisk/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/MixMonitor/index.md`
- **StopMixMonitor (dialplan app)** — `asterisk/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/StopMixMonitor/index.md`
- **Monitor (legacy dialplan app)** — `asterisk/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/Monitor/index.md`
- **StopMonitor** — `asterisk/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/StopMonitor/index.md`
- **PauseMonitor** — `asterisk/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/PauseMonitor/index.md`
- **UnpauseMonitor** — `asterisk/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/UnpauseMonitor/index.md`
- **ChangeMonitor** — `asterisk/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/ChangeMonitor/index.md`
- **MIXMONITOR (function)** — `asterisk/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/MIXMONITOR/index.md`
- **RECORDING_INFO (function)** — `asterisk/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/RECORDING_INFO/index.md`
- **MinivmRecord** — `asterisk/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/MinivmRecord/index.md`
- **Record (app)** — `asterisk/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/Record/index.md`
- **AMI MixMonitor action** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/MixMonitor/index.md`
- **AMI StopMixMonitor** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/StopMixMonitor/index.md`
- **AMI Monitor action** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/Monitor/index.md`
- **AMI StopMonitor** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/StopMonitor/index.md`
- **AMI PauseMonitor** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/PauseMonitor/index.md`
- **AMI UnpauseMonitor** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/UnpauseMonitor/index.md`
- **AMI ChangeMonitor** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/ChangeMonitor/index.md`
- **AMI MixMonitorMute** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/MixMonitorMute/index.md`
- **AMI Event MixMonitorStart** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Events/MixMonitorStart/index.md`
- **AMI Event MixMonitorStop** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Events/MixMonitorStop/index.md`
- **AMI Event MixMonitorMute** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Events/MixMonitorMute/index.md`
- **AMI Event MonitorStart** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Events/MonitorStart/index.md`
- **AMI Event MonitorStop** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Events/MonitorStop/index.md`
- **ARI Recordings REST API** — `asterisk/Asterisk_20_Documentation/API_Documentation/Asterisk_REST_Interface/Recordings_REST_API/index.md`
- **ARI Channels REST API** — `asterisk/Asterisk_20_Documentation/API_Documentation/Asterisk_REST_Interface/Channels_REST_API/index.md`
- **Curated: recording pipeline** — `asterisk/recording-pipeline.md`
- **Curated: recording best practices** — `shared/recording-best-practices.md`

## 2. CDR / CEL (call data, party resolution)

- **CDR (dialplan function)** — `asterisk/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/CDR/index.md`
- **CDR_PROP (function)** — `asterisk/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/CDR_PROP/index.md`
- **ForkCDR (app)** — `asterisk/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/ForkCDR/index.md`
- **ResetCDR (app)** — `asterisk/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/ResetCDR/index.md`
- **NoCDR (app)** — `asterisk/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/NoCDR/index.md`
- **CELGenUserEvent** — `asterisk/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/CELGenUserEvent/index.md`
- **CDR config (cdr.conf)** — `asterisk/Asterisk_20_Documentation/API_Documentation/Module_Configuration/cdr/index.md`
- **CEL config (cel.conf)** — `asterisk/Asterisk_20_Documentation/API_Documentation/Module_Configuration/cel/index.md`
- **AMI Event Cdr** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Events/Cdr/index.md`
- **AMI Event CEL** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Events/CEL/index.md`

## 3. AMI (monitoring & control)

**Connection/Auth/Filtering**
- **AMI overview (curated)** — `asterisk/ami-overview.md`
- **AMI Actions index (folder)** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/`
- **AMI Events index (folder)** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Events/`
- **Events (filter action)** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/Events/index.md`
- **Command** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/Command/index.md`
- **Getvar** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/Getvar/index.md`
- **Setvar** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/Setvar/index.md`
- **Status** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/Status/index.md`

**Call lifecycle events**
- **Newchannel** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Events/Newchannel/index.md`
- **Hangup (event)** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Events/Hangup/index.md`
- **DialBegin** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Events/DialBegin/index.md`
- **DialEnd** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Events/DialEnd/index.md`
- **BridgeCreate** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Events/BridgeCreate/index.md`
- **BridgeEnter** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Events/BridgeEnter/index.md`
- **BridgeLeave** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Events/BridgeLeave/index.md`
- **BridgeMerge** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Events/BridgeMerge/index.md`
- **BridgeDestroy** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Events/BridgeDestroy/index.md`

**Control actions**
- **Originate** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/Originate/index.md`
- **Hangup (action)** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/Hangup/index.md`
- **Redirect** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/Redirect/index.md`
- **Atxfer** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/Atxfer/index.md`
- **BlindTransfer** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/BlindTransfer/index.md`
- **CoreShowChannels** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/CoreShowChannels/index.md`
- **CoreStatus** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/CoreStatus/index.md`

## 4. ARI (modern app control)

- **ARI overview (curated)** — `asterisk/ari-overview.md`
- **Channels REST API** — `asterisk/Asterisk_20_Documentation/API_Documentation/Asterisk_REST_Interface/Channels_REST_API/index.md`
- **Bridges REST API** — `asterisk/Asterisk_20_Documentation/API_Documentation/Asterisk_REST_Interface/Bridges_REST_API/index.md`
- **Recordings REST API** — `asterisk/Asterisk_20_Documentation/API_Documentation/Asterisk_REST_Interface/Recordings_REST_API/index.md`
- **Applications REST API** — `asterisk/Asterisk_20_Documentation/API_Documentation/Asterisk_REST_Interface/Applications_REST_API/index.md`
- **Events REST API** — `asterisk/Asterisk_20_Documentation/API_Documentation/Asterisk_REST_Interface/Events_REST_API/index.md`
- **Endpoints REST API** — `asterisk/Asterisk_20_Documentation/API_Documentation/Asterisk_REST_Interface/Endpoints_REST_API/index.md`
- **Playbacks REST API** — `asterisk/Asterisk_20_Documentation/API_Documentation/Asterisk_REST_Interface/Playbacks_REST_API/index.md`
- **Sounds REST API** — `asterisk/Asterisk_20_Documentation/API_Documentation/Asterisk_REST_Interface/Sounds_REST_API/index.md`
- **Data models** — `asterisk/Asterisk_20_Documentation/API_Documentation/Asterisk_REST_Interface/Asterisk_REST_Data_Models/index.md`

## 5. PJSIP / SIP / Channels

- **PJSIP basics (curated)** — `asterisk/pjsip-basics.md`
- **PJSIPShowEndpoint** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/PJSIPShowEndpoint/index.md`
- **PJSIPShowEndpoints** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/PJSIPShowEndpoints/index.md`
- **PJSIPShowContacts** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/PJSIPShowContacts/index.md`
- **PJSIPShowAors** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/PJSIPShowAors/index.md`
- **PJSIPShowAuths** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/PJSIPShowAuths/index.md`
- **PJSIPHangup** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/PJSIPHangup/index.md`
- **PJSIPRegister** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/PJSIPRegister/index.md`
- **PJSIPUnregister** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/PJSIPUnregister/index.md`
- **PJSIPNotify** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/PJSIPNotify/index.md`
- **PJSIP config folder** — `asterisk/Configuration/Channel-Drivers/SIP/Configuring-res_pjsip/` (folder)
- **Channel variables / dialplan basics** — `asterisk/Configuration/Dialplan/` (folder)
- **Fundamentals (variables)** — `asterisk/Fundamentals/` (folder)

## 6. Queues (contact center / recording context)

- **QueueAdd** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/QueueAdd/index.md`
- **QueueRemove** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/QueueRemove/index.md`
- **QueuePause** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/QueuePause/index.md`
- **QueuePenalty** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/QueuePenalty/index.md`
- **QueueStatus** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/QueueStatus/index.md`
- **QueueSummary** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/QueueSummary/index.md`
- **QueueReload** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/QueueReload/index.md`
- **QueueReset** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/QueueReset/index.md`
- **QueueLog (action)** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Actions/QueueLog/index.md`
- **QueueCallerJoin (event)** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Events/QueueCallerJoin/index.md`
- **QueueCallerLeave (event)** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Events/QueueCallerLeave/index.md`
- **QueueCallerAbandon (event)** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Events/QueueCallerAbandon/index.md`
- **QueueEntry (event)** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Events/QueueEntry/index.md`
- **QueueMemberAdded (event)** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Events/QueueMemberAdded/index.md`
- **QueueMemberPause (event)** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Events/QueueMemberPause/index.md`
- **QueueMemberPenalty (event)** — `asterisk/Asterisk_20_Documentation/API_Documentation/AMI_Events/QueueMemberPenalty/index.md`
- **Queue dialplan app folder** — `asterisk/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/` (search "Queue")

## 7. AGI (scripting hooks)

- **AGI commands index (folder)** — `asterisk/Asterisk_20_Documentation/API_Documentation/AGI_Commands/`
- **get_variable** — `asterisk/Asterisk_20_Documentation/API_Documentation/AGI_Commands/get_variable/index.md`
- **get_full_variable** — `asterisk/Asterisk_20_Documentation/API_Documentation/AGI_Commands/get_full_variable/index.md`
- **set_variable** — `asterisk/Asterisk_20_Documentation/API_Documentation/AGI_Commands/set_variable/index.md`
- **exec** — `asterisk/Asterisk_20_Documentation/API_Documentation/AGI_Commands/exec/index.md`
- **verbose** — `asterisk/Asterisk_20_Documentation/API_Documentation/AGI_Commands/verbose/index.md`
- **noop** — `asterisk/Asterisk_20_Documentation/API_Documentation/AGI_Commands/noop/index.md`
- **hangup** — `asterisk/Asterisk_20_Documentation/API_Documentation/AGI_Commands/hangup/index.md`
- **record_file** — `asterisk/Asterisk_20_Documentation/API_Documentation/AGI_Commands/record_file/index.md`
- **gosub** — `asterisk/Asterisk_20_Documentation/API_Documentation/AGI_Commands/gosub/index.md`
- **channel_status** — `asterisk/Asterisk_20_Documentation/API_Documentation/AGI_Commands/channel_status/index.md`
- **FastAGI / AGI server** — `asterisk/Configuration/Interfaces/Asterisk-Gateway-Interface-AGI/` (folder)

## 8. Features (in-call recording toggle)

- **features.conf / automon / automixmon** — search `asterisk/Configuration/Features/` (folder)
- **Feature codes** — `asterisk/Operation/` (folder)

## 9. FreePBX module development (BMO, hooks, dialplan)

- **BMO (Big Module Object) overview** — `freepbx/freepbx-open-source---freepbx-big-module-object--bmo.md`
- **BMO built-in classes** — `freepbx/freepbx-open-source---bmo-built-in-classes-12.md`, `freepbx/freepbx-open-source---bmo-built-in-classes-14.md`
- **BMO methods** — `freepbx/freepbx-open-source---bmo-methods.md`, `freepbx/freepbx-open-source---bmo-methods-15.md`
- **BMO hooks** — `freepbx/freepbx-open-source---bmo-hooks.md`
- **BMO DB helper** — `freepbx/freepbx-open-source---bmo-db_helper.md`
- **BMO logging** — `freepbx/freepbx-open-source---bmo-logging.md`
- **BMO AJAX calls** — `freepbx/freepbx-open-source---bmo-ajax-calls.md`
- **BMO request/self helper** — `freepbx/freepbx-open-source---bmo-request_helper.md`, `freepbx/freepbx-open-source---bmo-self_helper.md`
- **BMO search provider** — `freepbx/freepbx-open-source---bmo-search-provider.md`
- **BMO unit testing** — `freepbx/freepbx-open-source---bmo-unit-testing.md`
- **Module layout** — `freepbx/freepbx-open-source---module-layout.md`
- **module.xml** — `freepbx/freepbx-open-source---module.xml.md`, `freepbx/freepbx-open-source---module.xml-15.0-and-later.md`
- **Module hooks** — `freepbx/freepbx-open-source---module-hooking.md`, `freepbx/freepbx-open-source---module-hooks--updates.md`
- **Hooking dialplan (Extensions class)** — `freepbx/freepbx-open-source---extensions-class--manipulating-dialplan.md`
- **Module backup/restore** — `freepbx/freepbx-open-source---enabling-backup-and-restore-on-your-module.md`, `freepbx/freepbx-open-source---module-backup-restore-method-implementation.md`, `freepbx/freepbx-open-source---hooking-backup-settings-with-a-module.md`
- **Hooking bulk handler** — `freepbx/freepbx-open-source---hooking-bulk-handler.md`
- **Hooking fwconsole** — `freepbx/freepbx-open-source---hooking-in-to-fwconsole-framework-functions..md`
- **fwconsole development / adding commands** — `freepbx/freepbx-open-source---fwconsole-development.md`, `freepbx/freepbx-open-source---adding-fwconsole-commands.md`
- **Module signing/integrity** — `freepbx/freepbx-open-source---module-signing--integrity-validation.md`, `freepbx/freepbx-open-source---signing-your-own-modules.md`
- **Packaging modules** — `freepbx/freepbx-open-source---packaging-modules.md`
- **Restricting module install** — `freepbx/freepbx-open-source---restricting-module-installation.md`
- **Third-party module hosting** — `freepbx/freepbx-open-source---third-party-module-hosting.md`
- **Developer corner home** — `freepbx/freepbx-open-source---developer-corner-home.md`
- **FreePBX development** — `freepbx/freepbx-open-source---freepbx-development.md`
- **External development** — `freepbx/freepbx-open-source---external-freepbx-development.md`
- **Setting up dev env (v16/v17)** — `freepbx/freepbx-open-source---setting-up-a-development-environment-from-the-freepbx-distro--v16.md`, `freepbx/freepbx-open-source---setting-up-a-freepbx-17-development-environment.md`, `freepbx/freepbx-open-source---setting-up-a-development-environment-from-the-freepbx-distros.md`
- **Converting macro to gosub** — `freepbx/freepbx-open-source---converting-macro-to-gosub.md`
- **Macros** — `freepbx/freepbx-open-source---macros.md`
- **Module generator** — `freepbx/freepbx-open-source---module-generator.md`
- **UCP development** — `freepbx/freepbx-open-source---developing-for-ucp-14.md`, `freepbx/freepbx-open-source---ucp-development.md`
- **User manager hooking** — `freepbx/freepbx-open-source---user-manager-hooking-and-functions.md`
- **Filestore module** — `freepbx/freepbx-open-source---filestore-module.md`
- **HTML output from BMO** — `freepbx/freepbx-open-source---html-output-from-bmo.md`
- **New feature implementation** — `freepbx/freepbx-open-source---new-feature-implementation.md`
- **Global functions (2.10+)** — `freepbx/freepbx-open-source----global-functions-in-2.10-and-higher.md`
- **Adding floating right nav** — `freepbx/freepbx-open-source---adding-floating-right-nav-to-your-module.md`
- **Adding form buttons (action bar)** — `freepbx/freepbx-open-source---adding-form-buttons-to-your-module--action-bar.md`
- **FreePBX overview (curated)** — `freepbx/overview.md`

## 10. Issabel

- **Overview (curated)** — `issabel/overview.md`
- **Contact Center manual root** — `issabel/en/` (folder, index.md per page)
- **PBX setup (extensions, IVR, queues, trunks, routes, recordings)** — `issabel/en/pbx-setup/` (folder)
- **API** — `issabel/en/api/` (folder)
- **Installation** — `issabel/en/installation/` (folder)

## 11. Curated / shared

- **Recording pipeline (Asterisk)** — `asterisk/recording-pipeline.md`
- **AMI overview** — `asterisk/ami-overview.md`
- **ARI overview** — `asterisk/ari-overview.md`
- **PJSIP basics** — `asterisk/pjsip-basics.md`
- **FreePBX overview** — `freepbx/overview.md`
- **Issabel overview** — `issabel/overview.md`
- **Recording best practices** — `shared/recording-best-practices.md`

## 12. File paths / system (not in wiki; reference)

- Asterisk spool: `/var/spool/asterisk/monitor/`, `/var/spool/asterisk/recording/`
- Asterisk sounds: `/var/lib/asterisk/sounds/`
- Asterisk AGI: `/var/lib/asterisk/agi-bin/`
- FreePBX web root: `/var/www/html/admin/`, modules: `/var/www/html/admin/modules/`
- FreePBX DB: `asterisk` (config), `asteriskcdrdb` (CDR)
- Config files: `manager.conf`, `pjsip.conf`, `extensions.conf`, `features.conf`, `cdr.conf`, `cel.conf`, `ari.conf`, `http.conf`
- Logs: `/var/log/asterisk/full`, `/var/log/asterisk/messages`

---

**Usage rule for agents:** When working on SedaSanj recording/module topics, consult the
specific files above (not whole folders) to minimize token usage. Prefer curated
`*.md` at folder roots when available; fall back to versioned `Asterisk_20_Documentation`
pages for exact API syntax.
