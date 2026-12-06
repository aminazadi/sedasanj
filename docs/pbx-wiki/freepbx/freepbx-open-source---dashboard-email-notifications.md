---
title: FreePBX Open Source - Dashboard/Email Notifications
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10682726/FreePBX+Open+Source+-+Dashboard+Email+Notifications
system: freepbx
component: FreePBX Open Source - 2.10 and Higher
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

Adding and Removing Dashboard and Nightly email Notifications that show up in the FreePBX Dashboard is extremely easy.

### First Steps

Inside any module simply add:

wide1800

The only things we need to know is the rawname of our module (in module.xml) and a unique string to identify this notification.

wide1800

### Adding Notifications

Before adding a new notification it is essential for you to check to make sure you aren't adding duplicate notifications.

wide1800exists($rawname, $uid)) {
    //Process add or delete
} ]]>

#### Notification Types

There are six different types of notifications that can be managed on the dashboard. They all use the same parameters as listed below:

wide1800

##### Critical

wide1800add\_critical($module, $id, $display\_text, $extended\_text="", $link="", $reset=true, $candelete=false)]]>

##### Security

wide1800add\_security($module, $id, $display\_text, $extended\_text="", $link="", $reset=true, $candelete=false)]]>

##### Update

wide1800add\_update($module, $id, $display\_text, $extended\_text="", $link="", $reset=true, $candelete=false)]]>

##### Error

wide1800add\_error($module, $id, $display\_text, $extended\_text="", $link="", $reset=true, $candelete=false)]]>

##### Warning

wide1800add\_warning($module, $id, $display\_text, $extended\_text="", $link="", $reset=true, $candelete=false)]]>

##### Notice

wide1800add\_notice($module, $id, $display\_text, $extended\_text="", $link="", $reset=true, $candelete=false)]]>

### Removing Notifications

##### Delete

This will forcefully delete a notification, even if $candelete has been set to false

wide1800delete($rawname, $uid)]]>

##### Safe Delete

This won't delete a notification if $candelete was set to false

wide1800safe\_delete($rawname, $uid)]]>
