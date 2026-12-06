---
title: Digium Gateway Call Routing
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/12189785/Digium+Gateway+Call+Routing
system: freepbx
component: Digium GX00 Gateway Overview
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

## Introduction

This guide explains routing calls through your VOIP gateway to FreePBX

## Logging in

- Go to your gateway IP address
- Enter your username and password
- Click on Settings and Configuration
- Click on Call Routing Rules

## Creating a route

Click on **Create Call Routing Rule**

### Inbound

#### Name

Give your route a descriptive name

#### Call Comes From

Set to the T1 Port

#### Send Call Through

Select the FreePBX endpoint

### Outbound

#### Name

Give your route a descriptive name

#### Call Comes From

Set to the FreePBX endpoint

#### Send Call Through

Select the T1 Port

When you have each rule created click **Save Call Routing Rule**

You should end up with
