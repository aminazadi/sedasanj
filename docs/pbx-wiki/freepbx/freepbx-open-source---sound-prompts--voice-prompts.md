---
title: FreePBX Open Source - Sound Prompts (Voice Prompts)
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10683225/FreePBX+Open+Source+-+Sound+Prompts+Voice+Prompts
system: freepbx
component: FreePBX Open Source - Developer Corner Home
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

Recordings **MUST** be added to FreePBX as sln and sln16. If you are on a FreePBX system you can easily convert them with the FreePBX convert script: <https://gist.github.com/tm1000/3b5f6432292e284d666d06c3b1fd8e7f>

- FreePBX uses sound prompts from the following groups

  - Asterisk Core Prompts (Requires Sound Recordings 1.5 or newer for all prompts needed)  If using lower then 1.5 you may be missing some prompts that FreePBX uses.

    - These are provided by Numerous Authors and some packages have different licenses that you need to accept when installing the package from Sound Languages module in FreePBX 13.

      - Czech (cs)
      - Dutch (nl)
      - English (en) (Installed by default)
      - English (en\_AU)  Australia
      - English (en\_GB)  UK
      - French (fr)
      - Hebrew (hi)
      - Italian (it)
      - Japanese (ja)
      - Norwegian (no)
      - Polish (pl)
      - Russian (ru)
      - Spanish (es)
      - Swedish (sv)
      - Turkish (tw)
    - If you wish to submit a new language for FreePBX you will first need to make sure you have all the Core Sound Files for asterisk done and submitted as outlined [here](https://wiki.asterisk.org/wiki/display/AST/Asterisk+Sounds+Submission+Process).
  - FreePBX Custom Prompts

    - These are custom prompts that FreePBX had recorded for specific features inside FreePBX that did required specific sound prompts.  They are included in the actual modules of FreePBX for the following languages and do NOT need anything installed from Sound Languages  module.

      - Czech (cs)
      - Dutch (nl)
      - English (en) (Installed by default)
      - English (en\_AU) Australia
      - English (en\_GB)  UK
      - French (fr)
      - Hebrew (hi)
      - Italian (it)
      - Japanese (ja)
      - Norwegian (no)
      - Polish (pl)
      - Russian (ru)
      - Spanish (es)
      - Turkish (tw)
    - FreePBX Custom Prompts can be found here.  FreePBX Included Sound Prompts

      - If you would like to have these prompts recorded for any missing FreePBX Custom sound prompts and contribute them back to the project we will gladly accept them.  The artist that recorded them for Asterisk is outline here.  Sound Prompt Providers
