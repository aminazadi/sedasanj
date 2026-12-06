---
title: 'res_pjsip_publish_asterisk: SIP resource for inbound and outbound Asterisk
  event publications¶'
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Module_Configuration/res_pjsip_publish_asterisk/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# res\_pjsip\_publish\_asterisk: SIP resource for inbound and outbound Asterisk event publications

This configuration documentation is for functionality provided by res\_pjsip\_publish\_asterisk.

## Overview

*Inbound and outbound Asterisk event publication*

This module allows 'res\_pjsip' to send and receive Asterisk event publications.

## Configuration File: pjsip.conf

### [asterisk-publication]: The configuration for inbound Asterisk event publication

### Since

13.0.0

Publish is *COMPLETELY* separate from the rest of 'pjsip.conf'.

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| device\_state | Boolean | no | false | Whether we should permit incoming device state events. | 13.0.0 |
| device\_state\_filter | Custom |  | false | Optional regular expression used to filter what devices we accept events for. | 13.0.0 |
| devicestate\_publish | String |  | false | Optional name of a publish item that can be used to publish a request for full device state information. | 13.0.0 |
| mailbox\_state | Boolean | no | false | Whether we should permit incoming mailbox state events. | 13.0.0 |
| mailbox\_state\_filter | Custom |  | false | Optional regular expression used to filter what mailboxes we accept events for. | 13.0.0 |
| mailboxstate\_publish | String |  | false | Optional name of a publish item that can be used to publish a request for full mailbox state information. | 13.0.0 |
| type | None |  | false | Must be of type 'asterisk-publication'. | 13.0.0 |

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
