---
title: FreePBX Open Source - Resource Lists
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/11862037/FreePBX+Open+Source+-+Resource+Lists
system: freepbx
component: FreePBX Open Source - 15 Planned Changes and Features
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

## Overview

With Asterisk 13 comes the ability to use Resource Lists.   This page covers the implementation of this feature and how it interacts with the "internal plumbing". The sales pitch for resource lists is to lighten the load on the system.  In general hint subscriptions can be taxing on your PBX and on the network. The formula on the page suggest that each user adds n^2 subscriptions. At some point this stops scaling well and becomes limited. This should reduce that load and allow better scalability.

## Asterisk centric notes

### Configuration

This uses ini style configuration:

- `type`: Like with all items in `pjsip.conf`, a type must be specified to indicate what type of configuration object is being used. A "resource\_list" can be thought of as a narrowly-defined address of record. Like an AoR, it is addressable; SIP SUBSCRIBE messages are addressed to this resource.
- `event`: The SIP event package that this resource list supplies state for. Providing the event package name is essential for understanding how to interpret list items.
- `list_item`: Each of these is a resource in the list. In this case, each item is a dialplan extension and context in which to look up a hint. Note that list\_items may be listed on separate lines or they may be comma-separated on a single line. The comma-separated option allows for configuration in realtime.
- `full_state`: Indicates if notifications should contain the state of all list items. If set to "yes" then the full state of the list is sent on every state change. If set to "no" then only the resources whose states have changed will be sent in notifications. Note that RFC 4662 mandates certain times when a full state MUST be sent. Even if full\_state is set to "no" we will still send full state at those mandated times.
- `notification_batch_interval`: Indicates how many milliseconds to wait after an initial state change to accumulate further state changes before sending out a notification. In a very busy phone system, setting a reasonable interval will allow for multiple state changes to be sent to a subscriber at the same time. Setting the batch interval too high may result in seeing state changes too late or missing transient state changes altogether. Setting this to zero will cause notifications to be pushed out immediately when a state change occurs on a resource in the list.

wide1800

### Misc Notes

This seems to be tied in to PJSIP.  There is someone working to keep chan\_sip alive but It is unclear if the support for this component will survive in chan\_sip. (maybe we can get an opinion on this)

## Endpoint Centric Notes

### Phone support

Insert a list of phones that support this and gotchas

### Misc Notes

End points subscribe to a single resource which gets mapped to the resource list via  [RFC 4662 Resource List Subscriptions](http://www.rfc-editor.org/rfc/rfc4662.txt)

## Module Centric Notes

End Point Manager
