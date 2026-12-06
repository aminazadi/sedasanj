---
title: "Configuring a Webchat Channelâ\x80\x8B"
source: https://ccmanual.issabel.com/en/digital-campaigns/webchat-channel.html
system: issabel
component: en
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Configuring a Webchat Channel [â](#configuring-a-webchat-channel)

  

The integration of `WebChat` in `Issabel Contact Center` is done through the **Chatbroker** section, which acts as an intermediary. The configuration follows a series of steps that allow establishing the digital channel `WebChat` in `Issabel Contact Center`, customizing it, and linking it to the website where the live chat will be deployed.

## Prerequisites [â](#prerequisites)

Before performing the integration, you need:

- 1. Administrative access to the `Issabel PBX` panel.
- 2. Access to the `Contact Center` configuration within `Issabel PBX`, `Panel Manager`, and `Chatbroker`.
- 3. Access to the **source code** of the website where the `Webchat` will be integrated.
- 4. Design or customization of the **Widget** (optional).

## Steps to configure the `WebChat` channel [â](#steps-to-configure-the-webchat-channel)

To configure this type of digital channel, it is necessary to access the administration interface of the `PBX` with an account that has administrative permissions and navigate to `Contact Center` â `Panel Manager`. It is also possible to access it via the URL: `https://domain_pbx/fop2/admin`. Once there, you need to access the **Chatbroker** section.

### 1. Creating a new channel [â](#_1-creating-a-new-channel)

- In the **Chat Broker** tab, click on add to add a channel.
- Assign a name in the **Description** field, for example: "Customer Service Webchat".
- Select the channel type `Webchat` in the **Provider** field.

![Creating a new digital channel](/assets/chat_broker_main_interface_en.HUFcItfU.webp)

### 2. Configuring the WebChat [â](#_2-configuring-the-webchat)

You need to configure the **JSON** object that defines the chat parameters:

- **LANG:** Configures the chat language.
- **URL:** URL where the widget will be enabled.
- **BUBBLE\_COLOR:** Customizes the chat bubble color.
- **TEXT\_COLOR:** Color of the text inside the bubble.
- **AUTOCREATE\_USER:**
  - **false:** Name and email will be requested before starting the session.
  - **true:** An anonymous session will be created.
- **DID:** Unique identifier of the widget (no spaces or symbols).
- **Capabilities:** Select the SMS option.
- **Enable Voice / Enable Audio:** Leave them OFF (WebChat does not allow multimedia or voice notes).
- **Icon:** Keep the default value.

![Main Webchat parameters](/assets/web_chat_main_parameters.JTtxv89o.webp)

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

![Optional Webchat parameters 1](/assets/web_chat_optional_parameters_1.Y-YXDt1C.webp)

![Webchat business hours parameters 1](/assets/web_chat_business_hours_1.IhACBzzE.webp)

![Webchat business hours parameters 2](/assets/web_chat_business_hours_2.DYLda96s.webp)

![Webchat CSAT](/assets/webchat_CSAT.ZiH32veQ.webp)

![Final optional Webchat parameters](/assets/web_chat_optional_parameters_last.8gV_0ase.webp)

## Generating the Embed Code [â](#generating-the-embed-code)

- **Chat Broker** will generate a JavaScript code.
- Copy the **Webhook URL** of the configured channel.

## Integration into the Website [â](#integration-into-the-website)

- Open the website's **HTML** file.
- Paste the code before the closing `</body>` tag.

Example of generated code:

bash

```
<script src="https://domain_pbx.com/panel/admin/plugins/phonepro/webwidget/chat-widget.js"></script>
<script>
  fop2chatbroker.Setup({
    "page": "yourwebsite.com",
    "lang": "en",
    "bubble_color": "#1F2937",
    "text_color": "#FFFFFF",
    "autocreate_user": false
  });
</script>
```

## `WebChat` Test [â](#webchat-test)

- Access the website and verify that the chat widget appears correctly.
- Send a test message and confirm that it is visible to assigned agents from the [agent console](/en/agent-console/handle-chat.html).

This process allows the successful integration of the `WebChat` channel into `Issabel Contact Center`, facilitating real-time communication with customers. With the right configuration, responses, schedules, satisfaction surveys, CRM integration, and agent assignment can be customized to improve customer service and operational efficiency.

  

If there is any incorrect or incomplete information, or additional information needs to be generated, please write to [isscc@issabel.com](mailto:isscc@issabel.com)
