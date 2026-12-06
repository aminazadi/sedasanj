---
title: FreePBX Open Source - Module Generator
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10420851/FreePBX+Open+Source+-+Module+Generator
system: freepbx
component: FreePBX Open Source - Developer Corner Home
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

## Introduction

To improve the process of module creation the FreePBX team has built a generator that provides a basic module skeleton to start from.

If this is a FreePBX development environment the module will be loaded into the development directory, usually /usr/src/freepbx

If this is a standard installation the module will be loaded into the standard module directory, usually /var/www/html/admin/modules

### Authors

|  |
| --- |
| Luis Anghelo Abarca Villacis |
| Alberto Javier Santos Flores |
| J.P. Romero |
| James Finstrom |
| Andrew Nagy |

## Install

For those curious, the repository is located here: <https://github.com/FreePBX/freepbx-module-generator/tree/master>

wide1800

This will download the module builder phar and make it executable

## Use

Run the command

wide1800

Answer the questions

wide1800 2
What is your module's name (no spaces)? [helloworld] ariblacklist
What is your module's version? [14.0.1] 15.0.1
What is your module's description? [Generated Module] Blacklist calls with ARI
What is the license for this module? [AGPLv3]
  [0] GPLv2
  [1] GPLv3
  [2] AGPLv3
  [3] MIT
 > 2
What type of module is this? [Connectivity]
  [0] Admin
  [1] Applications
  [2] Connectivity
  [3] Reports
  [4] Settings
 > 1]]>

Confirm your information

wide1800

The module skeleton will be created

wide1800
Module ariblacklist successfully installed
 
Updating Hooks...
Done
 
Reloading
Reloading FreePBX
 
Successfully reloaded]]>

The module has been fully installed into freepbx and is ready for development

You can cd to the module in the above case ariblacklist and the following structure will be in place

wide1800

## What's Next?

After you've setup your module you're probably asking yourself, "Okay, what now?". The best next step would be starting with FreePBX Development to get a general overview of functions and methods from within FreePBX

Another great place to start is by looking over the FreePBX Internals wiki pages. These pages should help give you a brief overview of FreePBX and deep dive into specific functions and methods
