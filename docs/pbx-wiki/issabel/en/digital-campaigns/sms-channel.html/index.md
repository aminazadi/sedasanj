---
title: "Configuring an SMS Channel (Twilio)â\x80\x8B"
source: https://ccmanual.issabel.com/en/digital-campaigns/sms-channel.html
system: issabel
component: en
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Configuring an SMS Channel (Twilio) [â](#configuring-an-sms-channel-twilio)

  

The integration of an `SMS` channel for `Twilio` in `Issabel Contact Center` is done through the **Chat Broker** section, which acts as an intermediary. The configuration follows a series of steps that allow establishing the digital channel, customizing it, and linking it to the website where the live chat will be deployed.

## Prerequisites [â](#prerequisites)

Before performing the integration, you need:

- 1. Administrative access to the `Issabel PBX` panel.
- 2. Access to the `Contact Center` configuration within `Issabel PBX`, `Panel Manager`, and `Chat Broker`.

## Steps to configure the `SMS` channel [â](#steps-to-configure-the-sms-channel)

To configure this type of digital channel, it is necessary to access the administration interface of the `PBX` with an account that has administrative permissions and navigate to `Contact Center` â `Panel Manager`. It is also possible to access it via the URL: `https://domain_pbx/fop2/admin`. Once there, you need to access the **Chat Broker** section. In the start tab, click on add to create a channel.

![Creating a new digital channel](/assets/chat_broker_main_interface_en.HUFcItfU.webp)

### 1. Creating a new channel [â](#_1-creating-a-new-channel)

- Assign a name in the **Description** field, for example: "SMS Twilio".
- Select the channel type `twilio` in the **Provider** field.

### 2. Configuring the `SMS` channel for `Twilio` [â](#_2-configuring-the-sms-channel-for-twilio)

You need to configure the **JSON** object that defines the parameters of the **template** chat.

- **TWILIO\_ACCOUNT\_SID** and **TWILIO\_AUTH\_TOKEN** are the API credentials for Twilio. These can be found in the dashboard of the Twilio account to be linked.
- **PUBLIC\_URL:** Refers to the URL of the `Issabel` PBX.
- **DID:** This field must contain the full phone number of `Twilio` to be linked, including the country code and the **+** sign.
- **Capabilities:** Defines the capability of the digital channel to be created. **sms** for text messages only, and **mms** for text messages and some simple media.

![Main SMS Twilio channel parameters](/assets/twilio_channel_config.hyNl2zZm.webp)

![Twilio account credentials](/assets/account_credentials_twilio.3JifVYfg.webp)

### 3. Additional Configuration [â](#_3-additional-configuration)

**CRM**  
 An external CRM can be associated to manage customer interactions.   
**Welcome Message**  
 Customize it in the **AutoReply** field, for example:   
 "Hello! How can we help you today?"   
**Business Hours**

- Activate the **Enable business hours** field.
- Configure the days and hours in the **Manage** option.
- Allows sending automatic replies when the chat is outside business hours.

**CSAT Survey**

- Activate **Enable CSAT to ON**.
- Customize the evaluation questions such as:
  - **CSAT Survey Message:** Agent evaluation.
  - **CSAT Feedback Message:** Feedback request.
  - **CSAT Bye Message:** Goodbye message.
  - **CSAT Inactive Close Message:** Inactivity close message.

**Rating Tags**

- Tags can be added such as: **Support**, **Consulting**, **Sales**, **SPAM**, **Unwanted**, etc.
- If a tag contains spaces, use an underscore: **Unwanted**.

**Agent Assignment**

- Configure the extension groups in **Service Group**.
- Attention can be assigned to:
  - All extensions.
  - A specific group of agents.

**Bot Configuration**

- `Issabel Contact Center` has an interactive Bot for conversational flows.
- An external bot can be configured with the URL in the Bot URL field.
- If no bot is used, leave the default value **None**.

![Optional channel parameters 1](/assets/web_chat_optional_parameters_1.Y-YXDt1C.webp)

![Channel business hours parameters 1](/assets/web_chat_business_hours_1.IhACBzzE.webp)

![Channel business hours parameters 2](/assets/web_chat_business_hours_2.DYLda96s.webp)

![CSAT](/assets/webchat_CSAT.ZiH32veQ.webp)

![Final optional channel parameters](/assets/web_chat_optional_parameters_last.8gV_0ase.webp)

## Configuring the `Webhook` in `Twilio` [â](#configuring-the-webhook-in-twilio)

Once the `SMS` channel for `Twilio` has been created in `Chat Broker`, it is necessary to copy the associated `webhook` to place it in the corresponding section of the linked `Twilio` account. To do this, click on the "share" button located to the right of the list of available channels in `Chat Broker`.

![Share SMS Twilio Webhook](/assets/sms_share_webhook.oiU1ajqU.webp)

Then, go to the dashboard of the linked Twilio account and navigate to: **Phone Numbers** â **Manage** â **Active Numbers**. A list of active phone numbers available in the account will be displayed. Select the one corresponding to the previously created digital channel. Within the configuration of the selected phone number, at the bottom, there is a section where the webhook copied from `Chat Broker` must be pasted and saved. This allows the Twilio system to receive messages and route them to the `PBX`. For sending messages, numbers in the United States require completing an **A2P** registration and verification process. [Learn more](https://help.twilio.com/articles/1260800720410-What-is-A2P-10DLC).

![Twilio webhook configuration](/assets/sms_webhook_twilio.yEBGnX2M.webp)

## Testing the `SMS` Channel with `Twilio` [â](#testing-the-sms-channel-with-twilio)

- Send an `SMS` message to the configured channel number.
- Respond from the agent console.
- Send media depending on the configured channel capabilities to verify proper functionality (Optional).

![Verify SMS channel functionality in Twilio](/assets/sms_twilio_test_message.ZLvW3GaJ.webp)

This process allows the successful integration of the `SMS` channel for `Twilio` in `Issabel Contact Center`, facilitating real-time communication with customers. With the proper configuration, responses, business hours, satisfaction surveys, CRM integration, and agent assignment can be customized to improve attention and operational efficiency.

  

If there is any incorrect or incomplete information, or additional information needs to be generated, please write to [isscc@issabel.com](mailto:isscc@issabel.com)
