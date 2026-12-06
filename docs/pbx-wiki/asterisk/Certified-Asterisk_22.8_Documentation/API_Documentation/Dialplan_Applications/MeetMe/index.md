---
title: MeetMe()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/MeetMe/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MeetMe()

### Synopsis

MeetMe conference bridge.

### Since

0.1.12

### Description

Enters the user into a specified MeetMe conference. If the *confno* is omitted, the user will be prompted to enter one. User can exit the conference by hangup, or if the 'p' option is specified, by pressing '#'.

Note

The DAHDI kernel modules and a functional DAHDI timing source (see dahdi\_test) must be present for conferencing to operate properly. In addition, the chan\_dahdi channel driver must be loaded for the 'i' and 'r' options to operate at all.

### Syntax

```
MeetMe([confno,[options,[pin]]])
```

##### Arguments

- `confno` - The conference number
- `options`

  - `a` - Set admin mode.
  - `A` - Set marked mode.
  - `b` - Run AGI script specified in **MEETME\_AGI\_BACKGROUND** Default: 'conf-background.agi'.
  - `c` - Announce user(s) count on joining a conference.
  - `C` - Continue in dialplan when kicked out of conference.
  - `d` - Dynamically add conference.
  - `D` - Dynamically add conference, prompting for a PIN.
  - `e` - Select an empty conference.
  - `E` - Select an empty pinless conference.
  - `F` - Pass DTMF through the conference.
  - `G(x)` - Play an intro announcement in conference.

    - `x` **required** - The file to playback
  - `i` - Announce user join/leave with review.
  - `I` - Announce user join/leave without review.
  - `k` - Close the conference if there's only one active participant left at exit.
  - `l` - Set listen only mode (Listen only, no talking).
  - `m` - Set initially muted.
  - `M(class)` - Enable music on hold when the conference has a single caller. Optionally, specify a musiconhold class to use. If one is not provided, it will use the channel's currently set music class, or 'default'.

    - `class` **required**
  - `n` - Disable the denoiser. By default, if 'func\_speex' is loaded, Asterisk will apply a denoiser to channels in the MeetMe conference. However, channel drivers that present audio with a varying rate will experience degraded performance with a denoiser attached. This parameter allows a channel joining the conference to choose not to have a denoiser attached without having to unload 'func\_speex'.
  - `o` - Set talker optimization - treats talkers who aren't speaking as being muted, meaning (a) No encode is done on transmission and (b) Received audio that is not registered as talking is omitted causing no buildup in background noise.
  - `p(keys)` - Allow user to exit the conference by pressing '#' (default) or any of the defined keys. Dial plan execution will continue at the next priority following MeetMe. The key used is set to channel variable **MEETME\_EXIT\_KEY**.

    - `keys` **required**
  - `P` - Always prompt for the pin even if it is specified.
  - `q` - Quiet mode (don't play enter/leave sounds).
  - `r` - Record conference (records as **MEETME\_RECORDINGFILE** using format **MEETME\_RECORDINGFORMAT**. Default filename is 'meetme-conf-rec-${CONFNO}-${UNIQUEID}' and the default format is wav.
  - `s` - Present menu (user or admin) when '\*' is received (send to menu).
  - `t` - Set talk only mode. (Talk only, no listening).
  - `T` - Set talker detection (sent to manager interface and meetme list).
  - `v(mailbox@[context])` - Announce when a user is joining or leaving the conference. Use the voicemail greeting as the announcement. If the i or I options are set, the application will fall back to them if no voicemail greeting can be found.

    - `mailbox@[context]` **required** - The mailbox and voicemail context to play from. If no context provided, assumed context is default.
  - `w(secs)` - Wait until the marked user enters the conference.

    - `secs` **required**
  - `x` - Leave the conference when the last marked user leaves.
  - `X` - Allow user to exit the conference by entering a valid single digit extension **MEETME\_EXIT\_CONTEXT** or the current context if that variable is not defined.
  - `1` - Do not play message when first person enters
  - `S(x)` - Kick the user *x* seconds *after* he entered into the conference.

    - `x` **required**
  - `L(x:y:z)` - Limit the conference to *x* ms. Play a warning when *y* ms are left. Repeat the warning every *z* ms. The following special variables can be used with this option:

    - `CONF_LIMIT_TIMEOUT_FILE` - File to play when time is up.
    - `CONF_LIMIT_WARNING_FILE` - File to play as warning if *y* is defined. The default is to say the time remaining.
    - `x`
    - `y`
    - `z`
- `pin`

### See Also

- [Dialplan Applications MeetMeCount](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/MeetMeCount)
- [Dialplan Applications MeetMeAdmin](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/MeetMeAdmin)
- [Dialplan Applications MeetMeChannelAdmin](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/MeetMeChannelAdmin)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
