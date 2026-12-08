## Unreleased — AMINAZADI

- Added visibility controls to the API key and archive password fields.

## 1.6.3 — 2026-12-07 — AMINAZADI

- Updated the shared engine to recheck pending missed-call events and retain valid recordings when the server only acknowledges a missed-call event.
- Fixed missed-call polling with Issabel's native PDO prepares.

## 1.6.2 — 2026-12-06 — AMINAZADI

- Matched filtered recording legs to the original MixMonitor file.
- Filtered filenames in both MixMonitor audio leg options.
- Fixed repeated dialplan application and reported the location of a conflicting MixMonitor entry.

- Made recovery copies atomic and reported missing lsof with installation guidance.

## 1.6.1 — 2026-11-26 — AMINAZADI

- Added installation guards: a mismatched Issabel bootstrap or framework version is rejected before anything is written.
- Moved the management-page JavaScript to `assets/admin.js` and kept the CSRF token in an escaped data attribute.
- Switched the admin stylesheet to the bundled Yekan Bakh fonts.
- Updated the shared engine: call-party resolution (answered extension versus dialed number, installation identity in extension sync), internal-call direction for `exten-*` recordings, dialplan labels never uploaded as call numbers, `SS-UPL-1004` CDR grace and `recover-unresolved.php`.
- Live PBX certification remains pending (⚠ needs lab confirmation).

## 1.6.0 — 2026-10-31 — AMINAZADI

- Added explicit Issabel bootstrap/framework guards and a standalone management UI asset.
- Added the Issabel 4/5 frontend with a PHP 5.4-compatible web gateway and an independent PHP 7.4+ engine.
- Added generated-dialplan integration, original recording preservation, CDR adapters, health checks and signed beta updates.
- Added mandatory verified installation backups and rollback; live PBX certification remains pending.
