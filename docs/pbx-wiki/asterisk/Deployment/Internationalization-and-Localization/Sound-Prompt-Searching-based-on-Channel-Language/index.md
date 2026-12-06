---
title: Sound Prompt Searching based on Channel Language
source: https://docs.asterisk.org/Deployment/Internationalization-and-Localization/Sound-Prompt-Searching-based-on-Channel-Language/
system: asterisk
component: Deployment
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Sound Prompt Searching based on Channel Language

**How Asterisk Searches for Sound Prompts Based on Channel Language**

Each channel in Asterisk can be assigned a language by the channel driver. The channel's language code is split, piece by piece (separated by underscores), and used to build paths to look for sound prompts. Asterisk then uses the first file that is found.

This means that if we set the language to en\_GB\_female\_BT, for example, Asterisk would search for files in:

.../sounds/en\_GB\_female\_BT

.../sounds/en\_GB\_female

.../sounds/en\_GB

.../sounds/en

.../sounds

This scheme makes it easy to add new sound prompts for various language variants, while falling back to a more general prompt if there is no prompt recorded in the more specific variant.
