---
title: "Configuring a WhatsApp Channelâ\x80\x8B"
source: https://ccmanual.issabel.com/en/digital-campaigns/whatsapp-channel.html
system: issabel
component: en
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Configuring a WhatsApp Channel [â](#configuring-a-whatsapp-channel)

  

The integration of a `WhatsApp` channel in `Issabel Contact Center` is done through the **Chat Broker** section, which acts as an intermediary. The configuration follows a series of steps that allow establishing the digital channel, customizing it, and linking it to the website where the live chat will be deployed.

## Prerequisites Related to Meta [â](#prerequisites-related-to-meta)

Issabel Contact Center integrates the `WhatsApp` channel using the **official Meta API**. This integration requires that the client has a verified [Meta Business](https://business.facebook.com/) account and access to the Meta developer portal at [developers.facebook.com](https://developers.facebook.com/).   
  

It is assumed that the user performing this configuration:

- Understands Meta's business onboarding process and has completed the verification of their business account.
- Has access to create and manage a WhatsApp Business application in the Meta developer platform.
- Is authorized to generate tokens, configure webhooks, and link phone numbers using the WhatsApp API.

  
**Important:** Issabel does not manage commercial processes with Meta or provide access to WhatsApp Business numbers. The client must handle these requirements directly with Meta before proceeding with the technical configuration in Issabel Contact Center.

## System Sections Involved in This Setup [â](#system-sections-involved-in-this-setup)

Before performing the integration, you need:

- 1. Administrative access to the `Issabel PBX` panel.
- 2. Access to the `Contact Center` configuration within `Issabel PBX`, `Panel Manager`, and `Chat Broker`.

## Steps to configure the `WhatsApp` channel [â](#steps-to-configure-the-whatsapp-channel)

To configure this type of digital channel, it is necessary to access the administration interface of the `PBX` with an account that has administrative permissions and navigate to `Contact Center` â `Panel Manager`. It is also possible to access it via the URL: `https://domain_pbx/fop2/admin`. Once there, you need to access the **Chat Broker** section. In the start tab, click on add to create a channel.

![Creating a new digital channel](/assets/chat_broker_main_interface_en.HUFcItfU.webp)

### 1. Creating a new channel [â](#_1-creating-a-new-channel)

- Assign a name in the **Description** field, for example: "WhatsApp".
- Select the channel type `meta` in the **Provider** field.

### 2. Configuring the `Whatsapp` channel [â](#_2-configuring-the-whatsapp-channel)

You need to configure the **JSON** object that defines the parameters of the **template** chat:

- **PAGE\_ACCESS\_TOKEN:** The permanent token generated in the Meta developer management portal. (Later, it will be explained how to obtain this parameter from [Meta Business](https://business.facebook.com/)).
- **PAGE\_ID:** For the `WhatsApp` digital channel, this parameter is the phone number identifier of the associated `meta` application.
- **WEBHOOK\_VERIFY\_TOKEN:** A random token chosen by the user, required when configuring webhooks in the Meta developer portal.
- **PUBLIC\_URL:** The public URL of your server (not necessary when configuring a `WhatsApp` channel).
- **DID:** This field must contain the full `WhatsApp` number, including the country code, but without the **+** sign.
- **Capabilities:** Defines the capability of the digital channel to be created. **sms** for text messages only, **mms** for text messages and some media, and **full** to allow sending all types of resources through this channel (text, audio, video, documents, etc.).

![Main WhatsApp channel parameters](/assets/whatsapp_channel_main_parameters.NCey36ER.webp)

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

## Generating a Permanent Meta Access Token [â](#generating-a-permanent-meta-access-token)

For all processes related to the configuration and generation of tokens and webhooks for `WhatsApp` in `Meta`, a valid and verified application must be created for the [business portfolio](https://www.facebook.com/business/help/1710077379203657) of the account to be associated with the digital channel. [More information](https://developers.facebook.com/docs/development/create-an-app/).

Once a `Meta` app is created, go to the [Meta Business](https://business.facebook.com/) page, select the business portfolio of the account to be associated, navigate to **Settings** â **Users** â **System Users**. Here, a list of users with access to the selected business portfolio will be displayed. If no users exist, you can create them by assigning a name and role. You can also add or edit their access.

![Meta Business Portfolio System Users](/assets/system_users_list.DK5RKH1B.webp)

![Add Meta Business Portfolio System User](/assets/add_system_user_meta.hALlsocH.webp)

Select a user and click on **Generate Token**. A pop-up window will appear where you must follow a series of steps to generate the token for the `WhatsApp` digital channel.

- **Select app:** Select the application for which the token will be generated.
- **Set expiration:** Choose whether the token will expire after 60 days or have no expiration.
- **Assign permissions:** Finally, a list of permissions that the token will grant to the associated digital channel will be displayed. Select the **whatsapp\_business\_messaging** option.
- Click **Generate Token**, and `Meta` will generate a token based on the selected parameters. If this is the first time performing this process, you may be asked to authenticate again for security.
- Once the token is generated, it will appear on the screen. Copy it and paste it into the **PAGE\_ACCESS\_TOKEN** field of the **JSON** template in the `WhatsApp` channel configuration in `Chat Broker`.

![Select app for token](/assets/add_token_first_step_meta.OjHTVGNB.webp)

![Set token expiration](/assets/add_token_second_step_meta.hGYo_blA.webp)

![Assign token permissions](/assets/add_token_third_step_meta.D6IqX2e9.webp)

## Configuring the `WhatsApp` API in `Meta` [â](#configuring-the-whatsapp-api-in-meta)

In the `WhatsApp` API configuration area in `Meta`, important parameters can be obtained for configuring the channel in `Issabel Contact Center`. First, go to the [Meta Apps Panel](https://developers.facebook.com/apps/) and select the app to configure. Within the selected app, navigate to: **WhatsApp** â **API Configuration**. Here, a list of phone numbers associated with the app is displayed. Select the number to associate with the `WhatsApp` channel in `Issabel Contact Center`. The selected phone number must be entered in the **DID** field in the channel configuration in `Chat Broker`. The **phone number identifier** will also be displayed, which must be copied and pasted into the **PAGE\_ID** field of the **JSON** template in the channel configuration in `Chat Broker`. A temporary token with a 24-hour duration can also be generated and placed in the **PAGE\_ACCESS\_TOKEN** field of the **JSON** template for testing. If a permanent token is already available, it is not necessary to generate it from this section.

![WhatsApp API Configuration in Meta](/assets/api_configuration_meta_app.vCniq4mQ.webp)

![WhatsApp API Number Identifiers](/assets/meta_app_number_ids.nsvEV8YU.webp)

![Generate Temporary Token](/assets/token_generation_24_hours_meta_app.prjZUguB.webp)

## Configuring `Webhooks` API in `Meta` [â](#configuring-webhooks-api-in-meta)

Once the `WhatsApp` channel is created in `Chat Broker`, copy the associated `webhook` to place it in the corresponding section of the `Meta` app. To do this, click the "share" button located to the right of the list of available channels in `Chat Broker`.

![Share WhatsApp Webhook](/assets/share_webhook_whatsapp_channel.vUcPS_AN.webp)

Then, go to the [Panel](https://developers.facebook.com/apps/) of the associated app and navigate to: **WhatsApp** â **Quick Start**. Within the available options, select **Configure Webhooks**.

![Access Webhook Configuration](/assets/web_hook_configuration_meta_app.O09NOb0X.webp)

From the `WhatsApp` `webhooks` configuration window, configure two important parameters:

- **Callback URL:** Refers to the URL where `Meta` will send events. Enter the webhook link copied from the corresponding channel created in `Chat Broker`.
- **Verification Token:** Refers to the token created when creating the `webhook` endpoint. Enter the value of the **WEBHOOK\_VERIFY\_TOKEN** field from the **JSON** template of the channel.

Once both parameters are configured, click **Verify and Save**. If there are errors, verify that the tokens and webhooks are correct and repeat the process. If there are no errors, the **messages** field within the webhook fields should show as **subscribed**.

![WhatsApp Webhook Configuration](/assets/web_hook_meta_app_setup.CIQnn_Ap.webp)

![Webhook Message Subscription](/assets/webhook_meta_app_message_suscription.7tCKHCek.webp)

## Testing the `WhatsApp` Channel [â](#testing-the-whatsapp-channel)

- Send a WhatsApp message to the configured channel number.
- Respond from the agent console.
- Send media depending on the configured channel capabilities to verify proper functionality (Optional).

![Verify WhatsApp Channel Functionality](/assets/whatsapp_channel_test.RkIUU1bC.webp)

This process allows the successful integration of the `WhatsApp` channel in `Issabel Contact Center`, facilitating real-time communication with customers. With the proper configuration, responses, business hours, satisfaction surveys, CRM integration, and agent assignment can be customized to improve attention and operational efficiency.

  

If there is any incorrect or incomplete information, or additional information needs to be generated, please write to [isscc@issabel.com](mailto:isscc@issabel.com)
