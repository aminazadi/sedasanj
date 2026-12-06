---
title: "Manual Dialingâ\x80\x8B"
source: https://ccmanual.issabel.com/en/agent-console/manual-dialing.html
system: issabel
component: en
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Manual Dialing [â](#manual-dialing)

  

Within the `agent console` of `Issabel Contact Center`, manual dialing can be performed in several ways, offering flexibility and speed depending on the agentâs preference or operation context.

## 1. Dialing from the Side Menu (Dialpad) [â](#_1-dialing-from-the-side-menu-dialpad)

By opening the side menu and accessing the **Dialpad**, agents can enter the number using the mouse. This is especially useful when using the interface on devices without a keyboard or when copying a number is not feasible.

![Dialpad example](/assets/manual_dial_dialpad.P9_s84Eb.webp)

![Dialpad example continue](/assets/manual_dial_dialpad2.HA5Iw7df.webp)

## 2. Quick Dial Field [â](#_2-quick-dial-field)

The **Quick Dial field** allows agents to paste or type the number directly from the keyboard. After entering the number, clicking the **Dial** button will initiate the call. This is the most direct method for manual dialing.

![Quick dial input example](/assets/manual_dial_quickfield.1di4DDAZ.webp)

## 3. Search by Contact Name [â](#_3-search-by-contact-name)

In the **status bar**, the agent can type a contactâs name into the quick dial box. If the contact exists in the `contact directory`, the system will display all available numbers associated with that contact, allowing the agent to select one for dialing.

![Name-based dialing](/assets/manual_dial_byname.YXYuiJoK.webp)

## 4. Click to Call from Contact Directory [â](#_4-click-to-call-from-contact-directory)

From the `contact directory`, agents can directly initiate a call by clicking on the contactâs phone number. This **click-to-call** action sends the call to the agentâs extension, streamlining the dialing process.

![Click-to-call example](/assets/manual_dial_clicktocall.KBBlGpni.webp)

## Dialing Rules [â](#dialing-rules)

It is important to follow the dialing pattern defined in the **outbound route** configuration of `Issabel PBX`. Any number dialed must match the format established during system setup (for example, with or without area code or international prefix).

  

If a number is not processed correctly, verify the dialing pattern under **PBX â Outbound Routes** and confirm the associated **trunk** accepts the number format being dialed.

  

If there is any incorrect or incomplete information, or additional information needs to be generated, please write to [isscc@issabel.com](mailto:isscc@issabel.com).
