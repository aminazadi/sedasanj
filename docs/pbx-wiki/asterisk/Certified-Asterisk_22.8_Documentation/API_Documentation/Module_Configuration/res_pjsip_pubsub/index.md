---
title: 'res_pjsip_pubsub: Module that implements publish and subscribe support.¶'
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Module_Configuration/res_pjsip_pubsub/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# res\_pjsip\_pubsub: Module that implements publish and subscribe support.

This configuration documentation is for functionality provided by res\_pjsip\_pubsub.

## Configuration File: pjsip.conf

### [subscription\_persistence]: Persists SIP subscriptions so they survive restarts.

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| contact\_uri | String |  | false | The Contact URI of the dialog for the subscription |  |
| cseq | Unsigned Integer | 0 | false | The sequence number of the next NOTIFY to be sent |  |
| endpoint | Custom |  | false | The name of the endpoint that subscribed |  |
| expires | Custom |  | false | The time at which the subscription expires |  |
| generator\_data | Custom |  | false | If set, contains persistence data for all generators of content for the subscription. |  |
| local\_name | String |  | false | The local address the subscription was received on |  |
| local\_port | Unsigned Integer | 0 | false | The local port the subscription was received on |  |
| packet | String |  | false | Entire SIP SUBSCRIBE packet that created the subscription |  |
| prune\_on\_boot | Boolean | no | false | If set, indicates that the contact used a reliable transport and therefore the subscription must be deleted after an asterisk restart. |  |
| src\_name | String |  | false | The source address of the subscription |  |
| src\_port | Unsigned Integer | 0 | false | The source port of the subscription |  |
| tag | Custom |  | false | The local tag of the dialog for the subscription |  |
| transport\_key | String | 0 | false | The type of transport the subscription was received on |  |

### [resource\_list]: Resource list configuration parameters.

### Since

13.0.0

This configuration object allows for RFC 4662 resource list subscriptions to be specified. This can be useful to decrease the amount of subscription traffic that a server has to process.

Note

Current limitations limit the size of SIP NOTIFY requests that Asterisk sends to double that of the PJSIP maximum packet length. If your resource list notifications are larger than this maximum, you will need to make adjustments.

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| [event](#event) | String |  | false | The SIP event package that the list resource belong to. | 13.0.0 |
| [full\_state](#full_state) | Boolean | no | false | Indicates if the entire list's state should be sent out. | 13.0.0 |
| [list\_item](#list_item) | Custom |  | false | The name of a resource to report state on | 13.0.0 |
| [notification\_batch\_interval](#notification_batch_interval) | Unsigned Integer | 0 | false | Time Asterisk should wait, in milliseconds, before sending notifications. | 13.0.0 |
| [resource\_display\_name](#resource_display_name) | Boolean | no | false | Indicates whether display name of resource or the resource name being reported. | 16.25.0, 18.11.0, 19.3.0 |
| type | None |  | false | Must be of type 'resource\_list' | 13.0.0 |

#### Configuration Option Descriptions

##### event

Since: 13.0.0

The SIP event package describes the types of resources that Asterisk reports the state of.

- `presence` - Device state and presence reporting.
- `dialog` - This is identical to *presence*.
- `message-summary` - Message-waiting indication (MWI) reporting.

##### full\_state

Since: 13.0.0

If this option is enabled, and a resource changes state, then Asterisk will construct a notification that contains the state of all resources in the list. If the option is disabled, Asterisk will construct a notification that only contains the states of resources that have changed.

Note

Even with this option disabled, there are certain situations where Asterisk is forced to send a notification with the states of all resources in the list. When a subscriber renews or terminates its subscription to the list, Asterisk MUST send a full state notification.

##### list\_item

Since: 13.0.0

In general Asterisk looks up list items in the following way:

1. Check if the list item refers to another configured resource list.
2. Pass the name of the resource off to event-package-specific handlers to find the specified resource.

The second part means that the way the list item is specified depends on what type of list this is. For instance, if you have the *event* set to 'presence', then list items should be in the form of dialplan\_extension@dialplan\_context. For 'message-summary' mailbox names should be listed.

##### notification\_batch\_interval

Since: 13.0.0

When a resource's state changes, it may be desired to wait a certain amount before Asterisk sends a notification to subscribers. This allows for other state changes to accumulate, so that Asterisk can communicate multiple state changes in a single notification instead of rapidly sending many notifications.

##### resource\_display\_name

Since: 16.25.0, 18.11.0, 19.3.0

If this option is enabled, the Display Name will be reported as resource name. If the *event* set to 'presence' or 'dialog', the non-empty HINT name will be set as the Display Name. The 'message-summary' is not supported yet.

### [inbound-publication]: The configuration for inbound publications

### Since

13.0.0

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| endpoint | Custom |  | false | Optional name of an endpoint that is only allowed to publish to this resource | 13.0.0 |
| type | None |  | false | Must be of type 'inbound-publication'. | 13.0.0 |

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
