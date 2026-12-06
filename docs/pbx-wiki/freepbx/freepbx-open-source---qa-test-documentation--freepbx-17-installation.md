---
title: 'FreePBX Open Source - QA Test Documentation: FreePBX 17 Installation'
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/902725672/FreePBX+Open+Source+-+QA+Test+Documentation+FreePBX+17+Installation
system: freepbx
component: FreePBX Open Source - FreePBX 17
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

## Objective

Intention of this section to document all the test scenarios which QA runs through to test the [FreePBX v17 Install Script](https://github.com/FreePBX/sng_freepbx_debian_install/blob/master/sng_freepbx_debian_install.sh).

## Test Cases

Documenting list of test cases against Script Version (SCRIPTVER variable).

| **Test#** |  | **Verification** | **v1.15 ( Release Date - TBD)** |  |  |
| --- | --- | --- | --- | --- | --- |
| 1 | Vultr Cloud VM Testing   1. Select Debian 12 VM 2. Install Freepbx script | 1. Confirm FreePBX install script is updating repos to “Bookwarm” 2. FreePBX installs successfully. 3. “apt-update” should not update to Debian 13.x 4. Confirm the `freepbx17`, `nodejs` , `sangoma-pbx17`packages are “hold” (not upgradable). |  |  |  |
| 2 | DigitalOcean Cloud VM Testing   1. Select Debian 12 VM 2. Install Freepbx script | Same as above |  |  |  |
| 3 | Netinstall ISO   1. Install Debian 12 ISO     1. Follow wiki steps. 2. Install Freepbx scrip | Same as above |  |  |  |
|  |  |  |  |  |  |
