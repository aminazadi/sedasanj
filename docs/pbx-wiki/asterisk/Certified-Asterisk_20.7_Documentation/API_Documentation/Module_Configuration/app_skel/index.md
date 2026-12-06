---
title: app_skel¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Module_Configuration/app_skel/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# app\_skel

This configuration documentation is for functionality provided by app\_skel.

## Configuration File: app\_skel.conf

### [globals]: Options that apply globally to app\_skel

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| [cheat](#cheat) |  |  |  | Should the computer cheat? |  |
| games |  |  |  | The number of games a single execution of SkelGuessNumber will play |  |

#### Configuration Option Descriptions

##### cheat

If enabled, the computer will ignore winning guesses.

### [sounds]: Prompts for SkelGuessNumber to play

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| lose |  | vm-goodbye |  | The sound file to play when a player loses |  |
| prompt |  | please-enter-yournumberqueue-less-than |  | A prompt directing the user to enter a number less than the max number |  |
| right\_guess |  | auth-thankyou |  | The sound file to play when a correct guess is made |  |
| too\_high |  |  |  | The sound file to play when a guess is too high |  |
| too\_low |  |  |  | The sound file to play when a guess is too low |  |
| wrong\_guess |  | vm-pls-try-again |  | The sound file to play when a wrong guess is made |  |

### [level]: Defined levels for the SkelGuessNumber game

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| max\_guesses |  |  |  | The maximum number of guesses before a game is considered lost |  |
| max\_number |  |  |  | The maximum in the range of numbers to guess (1 is the implied minimum) |  |

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
