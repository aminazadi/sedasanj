---
title: Conferencing with Asterisk¶
source: https://docs.asterisk.org/Configuration/Applications/Conferencing-Applications/
system: asterisk
component: Configuration
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Conferencing with Asterisk

Up until about Asterisk 1.6; app\_meetme was the main application providing conferencing style features. In Asterisk 1.6.2 the ConfBridge module was added and then rewritten in Asterisk 10.

Both MeetMe (now deprecated) and ConfBridge still exist in the latest Asterisk versions and provide different feature sets, but with plenty of overlap. Development attention is primarily given to ConfBridge these days and it is the recommended option for modern deployments when using a pre-built application.

There is a detailed [description of ConfBridge functionality](/Latest_API/API_Documentation/Dialplan_Applications/ConfBridge) on the wiki as well as the (now deprecated) [MeetMe application](/Latest_API/API_Documentation/Dialplan_Applications/MeetMe).

## Building your own conferencing application

Conferencing needs can be very specific to your business application. The conferencing applications included with Asterisk provide basic features that will work for many users.

If the included applications don't work for you then you might consider building your own application using the [Asterisk REST Interface](/Configuration/Interfaces/Asterisk-REST-Interface-ARI/Getting-Started-with-ARI). This will give you access to all the communication primitives needed and then you can write the logic you need in a language you are comfortable with.
