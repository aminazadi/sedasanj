# Phase 5 decision memo — replace the `callrecording` core patch with a dialplan hook

Date: 2026-11-29 · Scope: `freepbx-module/`, `module-engine/` · Status: accepted, lab items open

## Problem

`freepbx-module/patch-callrecording.php` rewrites two lines of
`/var/www/html/admin/modules/callrecording/functions.inc.php` so that
`${MONITOR_REC_OPTION}` and `${MIXMON_POST}` are wrapped in `${EVAL(...)}`. Without that
wrapper the MixMonitor arguments arrive with unevaluated `${...}` inside them. The price is
that FreePBX reports the signed `callrecording` module as altered (`TAMPERED`), and every
`fwconsole ma upgrade callrecording` / `ma refreshsignatures` silently restores the original
file, after which recordings keep being made but never reach the upload hook.

## Evidence (reviewed against upstream source, not guessed)

1. Asterisk substitutes variables in an application's data exactly once
   (`main/pbx.c` → `pbx_exec`); a variable *value* is copied verbatim and never re-scanned
   (`main/pbx_variables.c`). Recursion only happens when the variable *name* needs
   substitution (e.g. `${${FOO}}`). `EVAL()` exists precisely to force a second pass
   (`funcs/func_strings.c`). This is why the global `MONITOR_REC_OPTION`, whose value contains
   `${CALLFILENAME}`, arrives at MixMonitor literally.
2. `MixMonitor`'s post-recording command is expanded **when the recording starts**, not at
   hangup (`apps/app_mixmonitor.c`, `launch_monitor_thread`). `${CDR(duration)}` is therefore
   unavailable there — the engine already falls back to the WAV header duration.
3. Upstream `callrecording` is inconsistent: `sub-record-check` → `recordcheck` →
   tag `monitorcmd` (line 214/215 in 15/16/17) is **not** wrapped in `EVAL`, while
   `recq` (line 363) and `macro-one-touch-record` → `s` → tag `startrec` (line 391) already
   are (upstream commit in 16.0.9). The patch only has to mirror two lines.
4. FreePBX has a supported extension point for exactly this: a BMO module that implements
   `myDialplanHooks()` and `doDialplanHook($ext, $engine, $pri)`. `DialplanHooks` runs legacy
   `*_get_config` hooks at priority 100 and BMO hooks at the declared priority (default 500),
   sorted ascending, so our hook always runs after `callrecording_get_config`
   (`framework/.../BMO/DialplanHooks.class.php`).
5. `extensions::replace($section, $exten, $tag, $command)` is documented in the framework as
   "for modules that would like to hook into other modules and modify dialplan"; it keeps the
   tag and the priority position (`framework/.../extensions.class.php`). If the tag does not
   exist it appends at the end instead of failing — so the module must look the tag up first
   and must verify the generated dialplan afterwards.
6. `extensions_additional.conf` is regenerated on every `fwconsole reload`/`retrieve_conf`, is
   not covered by `module.sig`, and is therefore the right place for a self-healing hook.
   TAMPERED is only produced by `GPG::verifyModule()` comparing `module.sig` hashes of the
   module's own files; module upgrades and `refreshsignatures` re-unpack those files without a
   backup.
7. `globals_custom.conf` is included at the end of `[globals]`, so the managed block still wins
   over `addGlobal()`. ⚠ "last assignment wins" needs lab confirmation.
8. Asterisk AMI has `MixMonitor`/`StopMixMonitor` since 11.0.0, but AMI does not substitute
   `File`/`Options` (the client must pre-expand), and `MixMonitorStart`/`Stop` events only
   exist from Asterisk 16. That makes design B workable but adds a daemon, a manager
   credential and a stop/start race.
9. Conference recordings never went through `MixMonitor`/`MIXMON_POST`
   (`CONFBRIDGE(bridge,record_file)` path). This is a pre-existing gap, unchanged by all
   designs below.

## Designs and criteria

| criterion | A: own dialplan (rewrite recording) | **A3: dialplan hook + `replace()`** | B: AMI sidecar | C: AGI | D: keep patch |
|---|---|---|---|---|---|
| integrity / TAMPERED | clean | **clean** | clean | clean | TAMPERED stays |
| callrecording UI policy preserved | no (reimplemented) | **yes, untouched** | yes (follows callrecording) | hard | yes |
| stereo caller/callee | not achievable (nested vars) | **yes, same as today** | yes (pre-expanded r/t via GetVar) | yes | yes |
| added latency | none | **none** | ms + double-recording window | low | none |
| survives `ma upgrade callrecording` | yes | **yes (regenerated every reload)** | yes | yes | no |
| Issabel | n/a | unchanged (own path) | possible | possible | unchanged |
| ops burden | low | **low (no daemon, no credential)** | high (manager.conf) | medium | medium (watchdog) |
| dependence on upstream internals | high | **low (two stable lines)** | low | medium | low |

Decision: **A3**. `patch` stays the default for existing installations until the lab items
below are green; `dialplan` is opt-in first and becomes the default for fresh installs once
the matrix passes. Designs B and C are documented but not implemented; `hook_mode=ami` is a
reserved value that is rejected with an actionable error rather than silently ignored.

## Implementation shape

* `freepbx-module/lib/DialplanHook.php` — the two replacement targets, a tag-aware
  `replace()` that never falls back to `append`, and a verifier for the generated
  `extensions_additional.conf`.
* `Recuploader::myDialplanHooks()` / `doDialplanHook()` — only active when
  `hook_mode=dialplan`; writes `<state>/dialplan-hook.json` atomically.
* `Engine\HookMode` — mode file `<state>/hook-mode` (`patch|dialplan|off`, `ami` reserved),
  default `patch`, atomic writes, invalid values fail closed to `patch` **and** are reported
  with `SS-HOOK-1006`.
* `freepbx-module/hook-mode.php` — `status` and `set <mode>`; `set` rolls the core file back
  through the existing checksum-verified `patch-callrecording.php restore` before switching to
  dialplan/off, reloads the dialplan and verifies the hook.
* `Engine\CorePatch` — mode aware; `SS-HOOK-1005` keeps the meaning "the hook drifted": core
  hash drift in patch mode, missing/EVAL-less hook line in dialplan mode.
* Provisioning (`provision()`, `install.sh`, `activate.sh`) applies the patch only in patch
  mode and restores it otherwise; `uninstall()` still restores the core file.

## Lab items (⚠ needs lab confirmation — none of these ran on a real PBX yet)

1. Priority 500 really runs after `callrecording_get_config` (100) and `replace()` hits
   `recordcheck(monitorcmd)` / `s(startrec)`.
2. `fwconsole ma upgrade callrecording` and `ma refreshsignatures` leave the module
   `TAMPERED`-free after the next reload, with the hook still present.
3. Stereo output for inbound, outbound, internal, queue, transfer and parked calls; conference
   calls keep today's behaviour.
4. Switching `patch → dialplan → patch` leaves the core file byte-identical to upstream.
5. FreePBX 15 and Issabel: dialplan generation only (generation spike), no call test.

Generation was verified outside a PBX with the real framework `extensions` class and the
checked-in 15/16/17 `callrecording` sources: the replacement produces
`exten => recordcheck,n(monitorcmd),MixMonitor(...,a${EVAL(${MONITOR_REC_OPTION})}i(...)...,${EVAL(${MIXMON_POST})})`
and an unknown tag is skipped instead of appended. Asterisk/FreePBX runtime and the items
above remain open; the module reports `SS-HOOK-1005` until the hook is visible in the
generated dialplan, so a failed hook is loud instead of silent.

## Container lab run (2026-11-29, throwaway Docker containers, removed afterwards)

Two containers were used; neither is a FreePBX install, so items 1-4 above stay open.

**L2 — dialplan generation, FreePBX framework 16.0 `extensions` class + the 15/16/17
`callrecording` fixtures (PHP 8.2).** For every major, `DialplanHook::apply()` replaced
`sub-record-check,recordcheck(monitorcmd)` and `macro-one-touch-record,s(startrec)` in place
(2 applied, 0 skipped), the three `MixMonitor` lines kept their count, the queue line
`${EVAL(${MONITOR_OPTIONS})}` was untouched, `verifyGenerated()` passed, and a dialplan
without the callrecording tags was left alone (both targets skipped, no `MixMonitor` added).
Caveat: this used the 16.0 framework class for all three fixtures, so it proves tag/priority
handling, not the real `fwconsole reload` order (`DialplanHooks`, priority 500).

**L1 — Asterisk 20.7.0 built from source (Debian 12, `Local/` channel, the shipped globals
block with the `SS=$` trick, `MixMonitor(...,a${EVAL(${MONITOR_REC_OPTION})}i(...),${EVAL(${MIXMON_POST})})`).**
Results:

* `MIXMON_POST` ran with the directory, `CALLFILENAME`, `UNIQUEID` and caller ID resolved
  (`/tmp/rec/2026/11/29/`, `in-1001-1002-20261129-<uniqueid>`), i.e. the globals keep their
  `${...}`/`FILTER()` text at load time and the EVAL wrapper expands them when the recording
  starts. No literal `${` reached the shell.
* A caller ID of `1001$(touch /tmp/ss-injection-test)` arrived as
  `1001touchtmpss-injection-test` and no file appeared: the `FILTER()` allowlist holds.
* **The options really need the EVAL wrapper**: without it the recording had only the base
  `.wav` and no `recv_`/`trans_` legs, because `${MONITOR_REC_OPTION}` reached `MixMonitor` as
  literal text and `br()/t()` were never applied. The post command was resolved either way on
  Asterisk 20.7 (MixMonitor substitutes its command again at start), which is why the wrapper
  is kept for parity with the old patch and the upstream 16.0.9 fix rather than for the
  command alone.
* `${CDR(duration)}` was empty when the hook ran, confirming that `mix-stereo.php` must fall
  back to the merged file's duration.
* Setting `MONITOR_REC_OPTION`/`MIXMON_POST` as channel variables before `MixMonitor` (the
  rejected design A2) also expanded correctly, so channel-variable shadowing is a viable
  fallback if the generated-dialplan route ever breaks.
* Recording layout in the monitor directory matched the pipeline's expectation (base file plus
  `recv_`/`trans_` legs), but no audio frames were captured in this synthetic unbridged
  `Local/` call (files are header-only), so stereo content and `mix-stereo.php` output remain
  unverified (⚠ item 3).

