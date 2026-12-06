---
title: FreePBX Open Source - Feature Code Admin Class
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10649904/FreePBX+Open+Source+-+Feature+Code+Admin+Class
system: freepbx
component: FreePBX Open Source - 2.10 and Higher
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

The Feature Code class allows modules to add and/or remove feature codes from FreePBX, it also allows users to change these feature codes on the Feature Code Admin page. Adding and Removing feature codes is extremely easy.

### First Steps

For every feature code simply add this command, You'll need to know your module's rawname (in module.xml) and then define a unique featurecode name (for internal purposes):

wide1800

Example:

wide1800

### Defining Settings

#### Setting Description

Define the Description of the feature code which will be seen in Feature Code Admin  **(REQUIRED)**

wide1800setDescription('Pickup ParkedCall Prefix');]]>

#### Setting Help Text (Hover Bubble Text)

Define the help text that will be shown when users hover over the  icon next to your feature code

wide1800setHelpText('Defines the feature code to use for Direct Call Pickup');]]>

#### Set Default Feature Code Number

Define the default and initial feature code number **(REQUIRED)**

wide1800setDefault('\*85');]]>

#### Description

 Define whether this feature code should be a destination in the drop down destination boxes throughout FreePBX**(REQUIRED)**

wide1800setProvideDest(TRUE);]]>

### Save & Update

To commit your settings to the system make sure you run the update command listed below

wide1800update();]]>

### Retrieving Settings

#### Getting the User Defined Feature Code

This will get the User Defined Feature Code for your Feature Code (If the user changed it)

wide1800getCode();]]>

Alternatively you can get the feature code only if it's enabled in module admin

wide1800getCodeActive();]]>

#### Checking Feature Code Status

This will allow you to tell if the user has disabled or enabled the feature code

wide1800isEnabled();]]>

You can also enable the setting by running (make sure to run update() after!)

wide1800setEnabled(TRUE);]]>
