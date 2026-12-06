---
title: 'res_pjsip: SIP Resource using PJProject¶'
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Module_Configuration/res_pjsip/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# res\_pjsip: SIP Resource using PJProject

This configuration documentation is for functionality provided by res\_pjsip.

## Configuration File: pjsip.conf

### [endpoint]: Endpoint

### Since

12.0.0

The *Endpoint* is the primary configuration object. It contains the core SIP related options only, endpoints are *NOT* dialable entries of their own. Communication with another SIP device is accomplished via Addresses of Record (AoRs) which have one or more contacts associated with them. Endpoints *NOT* configured to use a 'transport' will default to first transport found in *pjsip.conf* that matches its type.

Example: An Endpoint has been configured with no transport. When it comes time to call an AoR, PJSIP will find the first transport that matches the type. A SIP URI of 'sip:5000@[11::33]' will use the first IPv6 transport and try to send the request.

If the anonymous endpoint identifier is in use an endpoint with the name "anonymous@domain" will be searched for as a last resort. If this is not found it will fall back to searching for "anonymous". If neither endpoints are found the anonymous endpoint identifier will not return an endpoint and anonymous calling will not be possible.

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| [100rel](#100rel) | Custom | yes | false | Allow support for RFC3262 provisional ACK tags | 12.2.0 |
| [accept\_multiple\_sdp\_answers](#accept_multiple_sdp_answers) | Boolean | no | false | Accept multiple SDP answers on non-100rel responses | 13.22.0, 15.5.0 |
| [accountcode](#accountcode) | String |  | false | An accountcode to set automatically on any channels created for this endpoint. | 13.5.0 |
| [acl](#acl) | Custom |  | false | List of IP ACL section names in acl.conf | 13.10.0 |
| [aggregate\_mwi](#aggregate_mwi) | Boolean | yes | false | Condense MWI notifications into a single NOTIFY. | 12.0.0 |
| allow | Codec |  | false | Media Codec(s) to allow | 13.0.0 |
| allow\_overlap | Boolean | yes | false | Enable RFC3578 overlap dialing support. | 13.15.0, 14.4.0 |
| allow\_subscribe | Boolean | yes | false | Determines if endpoint is allowed to initiate subscriptions with Asterisk. | 12.0.0 |
| allow\_transfer | Boolean | yes | false | Determines whether SIP REFER transfers are allowed for this endpoint | 12.0.0 |
| [allow\_unauthenticated\_options](#allow_unauthenticated_options) | Boolean | no | false | Skip authentication when receiving OPTIONS requests | 16.18.0, 18.4.0 |
| [aors](#aors) | String |  | false | AoR(s) to be used with the endpoint | 12.0.0 |
| [asymmetric\_rtp\_codec](#asymmetric_rtp_codec) | Boolean | no | false | Allow the sending and receiving RTP codec to differ | 13.13.0, 14.2.0 |
| [auth](#auth) | Custom |  | false | Authentication Object(s) associated with the endpoint | 12.2.0 |
| [bind\_rtp\_to\_media\_address](#bind_rtp_to_media_address) | Boolean | no | false | Bind the RTP instance to the media\_address | 13.8.0 |
| [bundle](#bundle) | Boolean | no | false | Enable RTP bundling | 15.0.0 |
| [call\_group](#call_group) | Custom |  | false | The numeric pickup groups for a channel. | 12.2.0 |
| [callerid](#callerid) | Custom |  | false | CallerID information for the endpoint | 12.2.0 |
| [callerid\_privacy](#callerid_privacy) | Custom | allowed\_not\_screened | false | Default privacy level | 12.7.0 |
| callerid\_tag | Custom |  | false | Internal id\_tag for the endpoint | 12.2.0 |
| [codec\_prefs\_incoming\_answer](#codec_prefs_incoming_answer) | Custom | prefer: pending, operation: intersect, keep: all | false | Codec negotiation prefs for incoming answers. | 18.0.0 |
| [codec\_prefs\_incoming\_offer](#codec_prefs_incoming_offer) | Custom | prefer: pending, operation: intersect, keep: all, transcode: allow | false | Codec negotiation prefs for incoming offers. | 18.0.0 |
| [codec\_prefs\_outgoing\_answer](#codec_prefs_outgoing_answer) | Custom | prefer: pending, operation: intersect, keep: all | false | Codec negotiation prefs for outgoing answers. | 18.0.0 |
| [codec\_prefs\_outgoing\_offer](#codec_prefs_outgoing_offer) | Custom | prefer: pending, operation: union, keep: all, transcode: allow | false | Codec negotiation prefs for outgoing offers. | 18.0.0 |
| [connected\_line\_method](#connected_line_method) | Custom | invite | false | Connected line method type | 12.2.0 |
| [contact\_acl](#contact_acl) | Custom |  | false | List of Contact ACL section names in acl.conf | 13.10.0 |
| [contact\_deny](#contact_deny) | Custom |  | false | List of Contact header addresses to deny | 13.10.0 |
| [contact\_permit](#contact_permit) | Custom |  | false | List of Contact header addresses to permit | 13.10.0 |
| [contact\_user](#contact_user) | Custom |  | false | Force the user on the outgoing Contact header to this value. | 13.12.0, 14.1.0 |
| context | String | default | false | Dialplan context for inbound sessions | 12.0.0 |
| [cos\_audio](#cos_audio) | Unsigned Integer | 0 | false | Priority for audio streams | 12.0.0 |
| [cos\_video](#cos_video) | Unsigned Integer | 0 | false | Priority for video streams | 12.0.0 |
| [deny](#deny) | Custom |  | false | List of IP addresses to deny access from | 13.10.0 |
| [device\_state\_busy\_at](#device_state_busy_at) | Unsigned Integer | 0 | false | The number of in-use channels which will cause busy to be returned as device state | 12.0.0 |
| direct\_media | Boolean | yes | false | Determines whether media may flow directly between endpoints. | 12.0.0 |
| [direct\_media\_glare\_mitigation](#direct_media_glare_mitigation) | Custom | none | false | Mitigation of direct media (re)INVITE glare | 12.2.0 |
| [direct\_media\_method](#direct_media_method) | Custom | invite | false | Direct Media method type | 12.2.0 |
| disable\_direct\_media\_on\_nat | Boolean | no | false | Disable direct media session refreshes when NAT obstructs the media session | 12.0.0 |
| disallow |  |  |  | Media Codec(s) to disallow | 13.0.0 |
| [dtls\_auto\_generate\_cert](#dtls_auto_generate_cert) | Custom | no | false | Whether or not to automatically generate an ephemeral X.509 certificate | 15.2.0 |
| [dtls\_ca\_file](#dtls_ca_file) | Custom |  | false | Path to certificate authority certificate | 12.2.0 |
| [dtls\_ca\_path](#dtls_ca_path) | Custom |  | false | Path to a directory containing certificate authority certificates | 12.2.0 |
| [dtls\_cert\_file](#dtls_cert_file) | Custom |  | false | Path to certificate file to present to peer | 12.2.0 |
| [dtls\_cipher](#dtls_cipher) | Custom |  | false | Cipher to use for DTLS negotiation | 12.2.0 |
| [dtls\_fingerprint](#dtls_fingerprint) | Custom |  | false | Type of hash to use for the DTLS fingerprint in the SDP. | 12.7.0 |
| [dtls\_private\_key](#dtls_private_key) | Custom |  | false | Path to private key for certificate file | 12.2.0 |
| [dtls\_rekey](#dtls_rekey) | Custom | 0 | false | Interval at which to renegotiate the TLS session and rekey the SRTP session | 12.7.0 |
| [dtls\_setup](#dtls_setup) | Custom |  | false | Whether we are willing to accept connections, connect to the other party, or both. | 12.2.0 |
| [dtls\_verify](#dtls_verify) | Custom | no | false | Verify that the provided peer certificate is valid | 12.7.0 |
| [dtmf\_mode](#dtmf_mode) | Custom | rfc4733 | false | DTMF mode | 12.2.0 |
| [fax\_detect](#fax_detect) | Boolean | no | false | Whether CNG tone detection is enabled | 12.0.0 |
| [fax\_detect\_timeout](#fax_detect_timeout) | Unsigned Integer | 0 | false | How long into a call before fax\_detect is disabled for the call | 13.11.0 |
| [follow\_early\_media\_fork](#follow_early_media_fork) | Boolean | yes | false | Follow SDP forked media when To tag is different | 13.22.0, 15.5.0 |
| [follow\_redirect\_methods](#follow_redirect_methods) | Custom |  | false | Follow 3XX redirect responses for the defined SIP methods. | 20.18.0, 22.8.0, 23.2.0 |
| [force\_avp](#force_avp) | Boolean | no | false | Determines whether res\_pjsip will use and enforce usage of AVP, regardless of the RTP profile in use for this endpoint. | 12.4.0 |
| force\_rport | Boolean | yes | false | Force use of return port | 12.0.0 |
| from\_domain | String |  | false | Domain to use in From header for requests to this endpoint. | 12.0.0 |
| from\_user | Custom |  | false | Username to use in From header for requests to this endpoint. | 13.18.0, 14.7.0 |
| [g726\_non\_standard](#g726_non_standard) | Boolean | no | false | Force g.726 to use AAL2 packing order when negotiating g.726 audio | 13.5.0 |
| [geoloc\_incoming\_call\_profile](#geoloc_incoming_call_profile) | String |  | false | Geolocation profile to apply to incoming calls | 16.28.0, 18.14.0, 19.6.0 |
| [geoloc\_outgoing\_call\_profile](#geoloc_outgoing_call_profile) | String |  | false | Geolocation profile to apply to outgoing calls | 16.28.0, 18.14.0, 19.6.0 |
| ice\_support | Boolean | no | false | Enable the ICE mechanism to help traverse NAT | 12.0.0 |
| [identify\_by](#identify_by) | Custom | username,ip | false | Way(s) for the endpoint to be identified | 13.19.0, 15.2.0 |
| [ignore\_183\_without\_sdp](#ignore_183_without_sdp) | Boolean | no | false | Do not forward 183 when it doesn't contain SDP | 13.26.0, 16.3.0 |
| [inband\_progress](#inband_progress) | Boolean | no | false | Determines whether chan\_pjsip will indicate ringing using inband progress. | 12.0.0 |
| [incoming\_call\_offer\_pref](#incoming_call_offer_pref) | Custom | local | false | Preferences for selecting codecs for an incoming call. | 18.0.0 |
| [incoming\_mwi\_mailbox](#incoming_mwi_mailbox) | String |  | false | Mailbox name to use when incoming MWI NOTIFYs are received | 13.18.0, 14.7.0, 15.1.0 |
| language | String |  | false | Set the default language to use for channels created for this endpoint. | 12.0.0 |
| [mailboxes](#mailboxes) | String |  | false | NOTIFY the endpoint when state changes for any of the specified mailboxes | 12.0.0 |
| [max\_audio\_streams](#max_audio_streams) | Unsigned Integer | 1 | false | The maximum number of allowed audio streams for the endpoint | 15.0.0 |
| [max\_video\_streams](#max_video_streams) | Unsigned Integer | 1 | false | The maximum number of allowed video streams for the endpoint | 15.0.0 |
| [media\_address](#media_address) | Custom |  | false | IP address used in SDP for media handling | 18.22.0, 20.7.0, 21.2.0 |
| [media\_encryption](#media_encryption) | Custom | no | false | Determines whether res\_pjsip will use and enforce usage of media encryption for this endpoint. | 12.2.0 |
| [media\_encryption\_optimistic](#media_encryption_optimistic) | Boolean | no | false | Determines whether encryption should be used if possible but does not terminate the session if not achieved. | 13.1.0 |
| [media\_use\_received\_transport](#media_use_received_transport) | Boolean | no | false | Determines whether res\_pjsip will use the media transport received in the offer SDP in the corresponding answer SDP. | 12.4.0 |
| [message\_context](#message_context) | String |  | false | Context to route incoming MESSAGE requests to. | 13.5.0 |
| moh\_passthrough | Boolean | no | false | Determines whether hold and unhold will be passed through using re-INVITEs with recvonly and sendrecv to the remote side | 13.30.0 |
| moh\_suggest | String | default | false | Default Music On Hold class | 12.0.0 |
| mwi\_from\_user | String |  | false | Username to use in From header for unsolicited MWI NOTIFYs to this endpoint. | 12.0.0 |
| mwi\_subscribe\_replaces\_unsolicited | Boolean | no | false | An MWI subscribe will replace sending unsolicited NOTIFYs | 13.24.0, 15.7.0 |
| [named\_call\_group](#named_call_group) | Custom |  | false | The named pickup groups for a channel. | 12.2.0 |
| [named\_pickup\_group](#named_pickup_group) | Custom |  | false | The named pickup groups that a channel can pickup. | 12.2.0 |
| [notify\_early\_inuse\_ringing](#notify_early_inuse_ringing) | Boolean | no | false | Whether to notifies dialog-info 'early' on InUse&Ringing state | 13.17.0, 14.6.0 |
| one\_touch\_recording | Boolean | no | false | Determines whether one-touch recording is allowed for this endpoint. | 12.0.0 |
| [outbound\_auth](#outbound_auth) | Custom |  | false | Authentication object(s) used for outbound requests | 12.2.0 |
| [outbound\_proxy](#outbound_proxy) | String |  | false | Full SIP URI of the outbound proxy used to send requests | 12.0.0 |
| [outgoing\_call\_offer\_pref](#outgoing_call_offer_pref) | Custom | remote\_merge | false | Preferences for selecting codecs for an outgoing call. | 18.0.0 |
| [overlap\_context](#overlap_context) | String |  | false | Dialplan context to use for RFC3578 overlap dialing. | 18.17.0, 20.2.0 |
| [permit](#permit) | Custom |  | false | List of IP addresses to permit access from | 13.10.0 |
| [pickup\_group](#pickup_group) | Custom |  | false | The numeric pickup groups that a channel can pickup. | 12.2.0 |
| [preferred\_codec\_only](#preferred_codec_only) | Boolean | no | false | Respond to a SIP invite with the single most preferred codec (DEPRECATED) | 15.0.0 |
| [record\_off\_feature](#record_off_feature) | String | automixmon | false | The feature to enact when one-touch recording is turned off. | 12.0.0 |
| [record\_on\_feature](#record_on_feature) | String | automixmon | false | The feature to enact when one-touch recording is turned on. | 12.0.0 |
| [redirect\_method](#redirect_method) | Custom | user | false | How redirects received from an endpoint are handled | 12.2.0 |
| [refer\_blind\_progress](#refer_blind_progress) | Boolean | yes | false | Whether to notifies all the progress details on blind transfer | 13.17.0, 14.6.0 |
| [rewrite\_contact](#rewrite_contact) | Boolean | no | false | Allow Contact header to be rewritten with the source IP address-port | 12.0.0 |
| [rpid\_immediate](#rpid_immediate) | Boolean | no | false | Immediately send connected line updates on unanswered incoming calls. | 13.4.0 |
| [rtcp\_mux](#rtcp_mux) | Boolean | no | false | Enable RFC 5761 RTCP multiplexing on the RTP port | 13.15.0, 14.4.0 |
| rtp\_engine | String | asterisk | false | Name of the RTP engine to use for channels created for this endpoint | 12.0.0 |
| rtp\_ipv6 | Boolean | no | false | Allow use of IPv6 for RTP traffic | 12.0.0 |
| [rtp\_keepalive](#rtp_keepalive) | Unsigned Integer | 0 | false | Number of seconds between RTP comfort noise keepalive packets. | 13.5.0 |
| [rtp\_port\_end](#rtp_port_end) | Unsigned Integer | 0 | false | Per-endpoint ending RTP port number. | 20.20.0, 22.10.0, 23.4.0 |
| [rtp\_port\_start](#rtp_port_start) | Unsigned Integer | 0 | false | Per-endpoint starting RTP port number. | 20.20.0, 22.10.0, 23.4.0 |
| rtp\_symmetric | Boolean | no | false | Enforce that RTP must be symmetric | 12.0.0 |
| [rtp\_timeout](#rtp_timeout) | Unsigned Integer | 0 | false | Maximum number of seconds without receiving RTP (while off hold) before terminating call. | 13.5.0 |
| [rtp\_timeout\_hold](#rtp_timeout_hold) | Unsigned Integer | 0 | false | Maximum number of seconds without receiving RTP (while on hold) before terminating call. | 13.5.0 |
| [sdp\_owner](#sdp_owner) | String | - | false | String placed as the username portion of an SDP origin (o=) line. | 12.0.0 |
| [sdp\_session](#sdp_session) | String | Asterisk | false | String used for the SDP session (s=) line. | 12.0.0 |
| [security\_mechanisms](#security_mechanisms) | Custom |  | false | List of security mechanisms supported. | 21.0.0 |
| [security\_negotiation](#security_negotiation) | Custom | no | false | The kind of security agreement negotiation to use. Currently, only mediasec is supported. | 21.0.0 |
| send\_aoc | Boolean | no | false | Send Advice-of-Charge messages | 18.16.0, 20.1.0 |
| send\_connected\_line | Boolean | yes | false | Send Connected Line updates to this endpoint | 13.24.0, 16.1.0 |
| send\_diversion | Boolean | yes | false | Send the Diversion header, conveying the diversion information to the called user agent | 12.0.0 |
| send\_history\_info | Boolean | no | false | Send the History-Info header, conveying the diversion information to the called and calling user agents | 13.38.0, 16.15.0, 17.9.0, 18.1.0 |
| send\_pai | Boolean | no | false | Send the P-Asserted-Identity header | 12.0.0 |
| send\_rpid | Boolean | no | false | Send the Remote-Party-ID header | 12.0.0 |
| [set\_var](#set_var) | Custom |  | false | Variable set on a channel involving the endpoint. | 12.2.0 |
| [srtp\_tag\_32](#srtp_tag_32) | Boolean | no | false | Determines whether 32 byte tags should be used instead of 80 byte tags. | 12.0.0 |
| [stir\_shaken](#stir_shaken) | Custom | no | false | Enable STIR/SHAKEN support on this endpoint | 18.22.0, 20.7.0, 21.2.0 |
| [stir\_shaken\_profile](#stir_shaken_profile) | String |  | false | STIR/SHAKEN profile containing additional configuration options | 16.26.0, 18.12.0, 19.4.0 |
| sub\_min\_expiry | Unsigned Integer | 0 | false | The minimum allowed expiry time for subscriptions initiated by the endpoint. | 12.0.0 |
| [subscribe\_context](#subscribe_context) | String |  | false | Context for incoming MESSAGE requests. | 13.11.0 |
| [suppress\_moh\_on\_sendonly](#suppress_moh_on_sendonly) | Boolean | no | false | Suppress playing MOH to party A if party B sends "sendonly" or "inactive" in an SDP | 20.11.0, 21.6.0, 22.1.0 |
| [suppress\_q850\_reason\_headers](#suppress_q850_reason_headers) | Boolean | no | false | Suppress Q.850 Reason headers for this endpoint | 13.23.0, 15.6.0 |
| [t38\_bind\_udptl\_to\_media\_address](#t38_bind_udptl_to_media_address) | Boolean | no | false | Bind the UDPTL instance to the media\_adress | 16.22.0, 18.8.0 |
| [t38\_udptl](#t38_udptl) | Boolean | no | false | Whether T.38 UDPTL support is enabled or not | 12.0.0 |
| [t38\_udptl\_ec](#t38_udptl_ec) | Custom | none | false | T.38 UDPTL error correction method | 12.2.0 |
| [t38\_udptl\_ipv6](#t38_udptl_ipv6) | Boolean | no | false | Whether IPv6 is used for UDPTL Sessions | 12.0.0 |
| [t38\_udptl\_maxdatagram](#t38_udptl_maxdatagram) | Unsigned Integer | 0 | false | T.38 UDPTL maximum datagram size | 12.0.0 |
| [t38\_udptl\_nat](#t38_udptl_nat) | Boolean | no | false | Whether NAT support is enabled on UDPTL sessions | 12.0.0 |
| [tenantid](#tenantid) | String |  | false | The tenant ID for this endpoint. | 18.25.0, 20.10.0, 21.5.0 |
| [timers](#timers) | Custom | yes | false | Session timers for SIP packets | 12.2.0 |
| [timers\_min\_se](#timers_min_se) | Unsigned Integer | 90 | false | Minimum session timers expiration period | 12.0.0 |
| [timers\_sess\_expires](#timers_sess_expires) | Unsigned Integer | 1800 | false | Maximum session timer expiration period | 12.0.0 |
| tone\_zone | String |  | false | Set which country's indications to use for channels created for this endpoint. | 12.0.0 |
| [tos\_audio](#tos_audio) | Custom | 0 | false | DSCP TOS bits for audio streams | 12.2.0 |
| [tos\_video](#tos_video) | Custom | 0 | false | DSCP TOS bits for video streams | 12.2.0 |
| [transport](#transport) | String |  | false | Explicit transport configuration to use | 12.0.0 |
| trust\_connected\_line | Boolean | yes | false | Accept Connected Line updates from this endpoint | 13.24.0, 16.1.0 |
| [trust\_id\_inbound](#trust_id_inbound) | Boolean | no | false | Accept identification information received from this endpoint | 12.0.0 |
| [trust\_id\_outbound](#trust_id_outbound) | Boolean | no | false | Send private identification details to the endpoint. | 12.0.0 |
| type | None |  | false | Must be of type 'endpoint'. | 12.0.0 |
| [use\_avpf](#use_avpf) | Boolean | no | false | Determines whether res\_pjsip will use and enforce usage of AVPF for this endpoint. | 12.0.0 |
| use\_ptime | Boolean | no | false | Use Endpoint's requested packetization interval | 12.0.0 |
| user\_eq\_phone | Boolean | no | false | Determines whether a user=phone parameter is placed into the request URI if the user is determined to be a phone number | 13.2.0 |
| voicemail\_extension | Custom |  | false | The voicemail extension to send in the NOTIFY Message-Account header | 13.9.0 |
| [webrtc](#webrtc) | Boolean | no | false | Defaults and enables some options that are relevant to WebRTC | 15.0.0 |

#### Configuration Option Descriptions

##### 100rel

Since: 12.2.0

- `no` - If set to 'no', do not support transmission of reliable provisional responses. As UAS, if an incoming request contains 100rel in the Required header, it is rejected with 420 Bad Extension.
- `required` - If set to 'required', require provisional responses to be sent and received reliably. As UAS, incoming requests without 100rel in the Supported header are rejected with 421 Extension Required. As UAC, outgoing requests will have 100rel in the Required header.
- `peer_supported` - If set to 'peer\_supported', send provisional responses reliably if the request by the peer contained 100rel in the Supported or Require header. As UAS, if an incoming request contains 100rel in the Supported header, send 1xx responses reliably. If the request by the peer does not contain 100rel in the Supported and Require header, send responses normally. As UAC, outgoing requests will contain 100rel in the Supported header.
- `yes` - If set to 'yes', indicate the support of reliable provisional responses and PRACK them if required by the peer. As UAS, if the incoming request contains 100rel in the Supported header but not in the Required header, send 1xx responses normally. If the incoming request contains 100rel in the Required header, send 1xx responses reliably. As UAC add 100rel to the Supported header and PRACK 1xx responses if required.

##### accept\_multiple\_sdp\_answers

Since: 13.22.0, 15.5.0

On outgoing calls, if the UAS responds with different SDP attributes on non-100rel 18X or 2XX responses (such as a port update) AND the To tag on the subsequent response is the same as that on the previous one, process the updated SDP. This can happen when the UAS needs to change ports for some reason such as using a separate port for custom ringback.

Note

This option must also be enabled in the 'system' section for it to take effect here.

##### accountcode

Since: 13.5.0

If specified, any channel created for this endpoint will automatically have this accountcode set on it.

##### acl

Since: 13.10.0

This matches sections configured in 'acl.conf'. The value is defined as a list of comma-delimited section names.

##### aggregate\_mwi

Since: 12.0.0

When enabled, *aggregate\_mwi* condenses message waiting notifications from multiple mailboxes into a single NOTIFY. If it is disabled, individual NOTIFYs are sent for each mailbox.

##### allow\_unauthenticated\_options

Since: 16.18.0, 18.4.0

RFC 3261 says that the response to an OPTIONS request MUST be the same had the request been an INVITE. Some UAs use OPTIONS requests like a 'ping' and the expectation is that they will return a 200 OK.

Enabling 'allow\_unauthenticated\_options' will skip authentication of OPTIONS requests for the given endpoint.

There are security implications to enabling this setting as it can allow information disclosure to occur - specifically, if enabled, an external party could enumerate and find the endpoint name by sending OPTIONS requests and examining the responses.

##### aors

Since: 12.0.0

List of comma separated AoRs that the endpoint should be associated with.

##### asymmetric\_rtp\_codec

Since: 13.13.0, 14.2.0

When set to "yes" the codec in use for sending will be allowed to differ from that of the received one. PJSIP will not automatically switch the sending one to the receiving one.

##### auth

Since: 12.2.0

This is a comma-delimited list of *auth* sections defined in *pjsip.conf* to be used to verify inbound connection attempts.

Endpoints without an authentication object configured will allow connections without verification.

Note

Using the same auth section for inbound and outbound authentication is not recommended. There is a difference in meaning for an empty realm setting between inbound and outbound authentication uses. See the auth realm description for details.

##### bind\_rtp\_to\_media\_address

Since: 13.8.0

If media\_address is specified, this option causes the RTP instance to be bound to the specified ip address which causes the packets to be sent from that address.

##### bundle

Since: 15.0.0

With this option enabled, Asterisk will attempt to negotiate the use of bundle. If negotiated this will result in multiple RTP streams being carried over the same underlying transport. Note that enabling bundle will also enable the rtcp\_mux option.

##### call\_group

Since: 12.2.0

Can be set to a comma separated list of numbers or ranges between the values of 0-63 (maximum of 64 groups).

##### callerid

Since: 12.2.0

Must be in the format 'Name ', or only ''.

##### callerid\_privacy

Since: 12.7.0

- `allowed_not_screened`
- `allowed_passed_screen`
- `allowed_failed_screen`
- `allowed`
- `prohib_not_screened`
- `prohib_passed_screen`
- `prohib_failed_screen`
- `prohib`
- `unavailable`

##### codec\_prefs\_incoming\_answer

Since: 18.0.0

This is a string that describes how the codecs specified in an incoming SDP answer (pending) are reconciled with the codecs specified on an endpoint (configured) when receiving an SDP answer. The string actually specifies 4 'name:value' pair parameters separated by commas. Whitespace is ignored and they may be specified in any order. Note that this option is reserved for future functionality.

Parameters:

- `prefer: < pending | configured >` -

  - `pending` - The codec list in the received SDP answer. (default)
  - `configured` - The codec list from the endpoint.
- `operation : < union | intersect | only_preferred | only_nonpreferred >` -

  - `union` - Merge the lists with the preferred codecs first.
  - `intersect` - Only common codecs with the preferred codecs first. (default)
  - `only_preferred` - Use only the preferred codecs.
  - `only_nonpreferred` - Use only the non-preferred codecs.
- `keep : < all | first >` -

  - `all` - After the operation, keep all codecs. (default)
  - `first` - After the operation, keep only the first codec.
- `transcode : < allow | prevent >` - The transcode parameter is ignored when processing answers.

Example:

```
codec_prefs_incoming_answer = keep: first
```

Use the defaults but keep oinly the first codec.  

##### codec\_prefs\_incoming\_offer

Since: 18.0.0

This is a string that describes how the codecs specified on an incoming SDP offer (pending) are reconciled with the codecs specified on an endpoint (configured) before being sent to the Asterisk core. The string actually specifies 4 'name:value' pair parameters separated by commas. Whitespace is ignored and they may be specified in any order. Note that this option is reserved for future functionality.

Parameters:

- `prefer: < pending | configured >` -

  - `pending` - The codec list from the caller. (default)
  - `configured` - The codec list from the endpoint.
- `operation : < intersect | only_preferred | only_nonpreferred >` -

  - `intersect` - Only common codecs with the preferred codecs first. (default)
  - `only_preferred` - Use only the preferred codecs.
  - `only_nonpreferred` - Use only the non-preferred codecs.
- `keep : < all | first >` -

  - `all` - After the operation, keep all codecs. (default)
  - `first` - After the operation, keep only the first codec.
- `transcode : < allow | prevent >` -

  - `allow` - Allow transcoding. (default)
  - `prevent` - Prevent transcoding.

Example:

```
codec_prefs_incoming_offer = prefer: pending, operation: intersect, keep: all, transcode: allow
```

Prefer the codecs coming from the caller. Use only the ones that are common. keeping the order of the preferred list. Keep all codecs in the result. Allow transcoding.  

##### codec\_prefs\_outgoing\_answer

Since: 18.0.0

This is a string that describes how the codecs that come from the core (pending) are reconciled with the codecs specified on an endpoint (configured) when sending an SDP answer. The string actually specifies 4 'name:value' pair parameters separated by commas. Whitespace is ignored and they may be specified in any order. Note that this option is reserved for future functionality.

Parameters:

- `prefer: < pending | configured >` -

  - `pending` - The codec list that came from the core. (default)
  - `configured` - The codec list from the endpoint.
- `operation : < union | intersect | only_preferred | only_nonpreferred >` -

  - `union` - Merge the lists with the preferred codecs first.
  - `intersect` - Only common codecs with the preferred codecs first. (default)
  - `only_preferred` - Use only the preferred codecs.
  - `only_nonpreferred` - Use only the non-preferred codecs.
- `keep : < all | first >` -

  - `all` - After the operation, keep all codecs. (default)
  - `first` - After the operation, keep only the first codec.
- `transcode : < allow | prevent >` - The transcode parameter is ignored when processing answers.

Example:

```
codec_prefs_incoming_answer = keep: first
```

Use the defaults but keep oinly the first codec.  

##### codec\_prefs\_outgoing\_offer

Since: 18.0.0

This is a string that describes how the codecs specified in the topology that comes from the Asterisk core (pending) are reconciled with the codecs specified on an endpoint (configured) when sending an SDP offer. The string actually specifies 4 'name:value' pair parameters separated by commas. Whitespace is ignored and they may be specified in any order. Note that this option is reserved for future functionality.

Parameters:

- `prefer: < pending | configured >` -

  - `pending` - The codec list from the core. (default)
  - `configured` - The codec list from the endpoint.
- `operation : < union | intersect | only_preferred | only_nonpreferred >` -

  - `union` - Merge the lists with the preferred codecs first. (default)
  - `intersect` - Only common codecs with the preferred codecs first. (default)
  - `only_preferred` - Use only the preferred codecs.
  - `only_nonpreferred` - Use only the non-preferred codecs.
- `keep : < all | first >` -

  - `all` - After the operation, keep all codecs. (default)
  - `first` - After the operation, keep only the first codec.
- `transcode : < allow | prevent >` -

  - `allow` - Allow transcoding. (default)
  - `prevent` - Prevent transcoding.

Example:

```
codec_prefs_outgoing_offer = prefer: configured, operation: union, keep: first, transcode: prevent
```

Prefer the codecs coming from the endpoint. Merge them with the codecs from the core keeping the order of the preferred list. Keep only the first one. No transcoding allowed.  

##### connected\_line\_method

Since: 12.2.0

Method used when updating connected line information.

- `invite` - When set to 'invite', check the remote's Allow header and if UPDATE is allowed, send UPDATE instead of INVITE to avoid SDP renegotiation. If UPDATE is not Allowed, send INVITE.
- `reinvite` - Alias for the 'invite' value.
- `update` - If set to 'update', send UPDATE regardless of what the remote Allows.

##### contact\_acl

Since: 13.10.0

This matches sections configured in 'acl.conf'. The value is defined as a list of comma-delimited section names.

##### contact\_deny

Since: 13.10.0

The value is a comma-delimited list of IP addresses. IP addresses may have a subnet mask appended. The subnet mask may be written in either CIDR or dotted-decimal notation. Separate the IP address and subnet mask with a slash ('/')

##### contact\_permit

Since: 13.10.0

The value is a comma-delimited list of IP addresses. IP addresses may have a subnet mask appended. The subnet mask may be written in either CIDR or dotted-decimal notation. Separate the IP address and subnet mask with a slash ('/')

##### contact\_user

Since: 13.12.0, 14.1.0

On outbound requests, force the user portion of the Contact header to this value.

##### cos\_audio

Since: 12.0.0

See https://docs.asterisk.org/Configuration/Channel-Drivers/IP-Quality-of-Service for more information about QoS settings

##### cos\_video

Since: 12.0.0

See https://docs.asterisk.org/Configuration/Channel-Drivers/IP-Quality-of-Service for more information about QoS settings

##### deny

Since: 13.10.0

The value is a comma-delimited list of IP addresses. IP addresses may have a subnet mask appended. The subnet mask may be written in either CIDR or dotted-decimal notation. Separate the IP address and subnet mask with a slash ('/')

##### device\_state\_busy\_at

Since: 12.0.0

When the number of in-use channels for the endpoint equal to or greater than the devicestate\_busy\_at setting the PJSIP channel driver will return busy as the device state instead of in use.

##### direct\_media\_glare\_mitigation

Since: 12.2.0

This setting attempts to avoid creating INVITE glare scenarios by disabling direct media reINVITEs in one direction thereby allowing designated servers (according to this option) to initiate direct media reINVITEs without contention and significantly reducing call setup time.

A more detailed description of how this option functions can be found in the Asterisk documentation https://docs.asterisk.org/Configuration/Channel-Drivers/SIP/Concepts/SIP-Direct-Media-Reinvite-Glare-Avoidance/

- `none`
- `outgoing`
- `incoming`

##### direct\_media\_method

Since: 12.2.0

Method for setting up Direct Media between endpoints.

- `invite`
- `reinvite` - Alias for the 'invite' value.
- `update`

##### dtls\_auto\_generate\_cert

Since: 15.2.0

If enabled, Asterisk will generate an X.509 certificate for each DTLS session. This option only applies if *media\_encryption* is set to 'dtls'. This option will be automatically enabled if 'webrtc' is enabled and 'dtls\_cert\_file' is not specified.

##### dtls\_ca\_file

Since: 12.2.0

This option only applies if *media\_encryption* is set to 'dtls'.

##### dtls\_ca\_path

Since: 12.2.0

This option only applies if *media\_encryption* is set to 'dtls'.

##### dtls\_cert\_file

Since: 12.2.0

This option only applies if *media\_encryption* is set to 'dtls'.

##### dtls\_cipher

Since: 12.2.0

This option only applies if *media\_encryption* is set to 'dtls'.

Many options for acceptable ciphers. See link for more:

http://www.openssl.org/docs/apps/ciphers.html#CIPHER\_STRINGS

##### dtls\_fingerprint

Since: 12.7.0

This option only applies if *media\_encryption* is set to 'dtls'.

- `SHA-256`
- `SHA-1`

##### dtls\_private\_key

Since: 12.2.0

This option only applies if *media\_encryption* is set to 'dtls'.

##### dtls\_rekey

Since: 12.7.0

This option only applies if *media\_encryption* is set to 'dtls'.

If this is not set or the value provided is 0 rekeying will be disabled.

##### dtls\_setup

Since: 12.2.0

This option only applies if *media\_encryption* is set to 'dtls'.

- `active` - res\_pjsip will make a connection to the peer.
- `passive` - res\_pjsip will accept connections from the peer.
- `actpass` - res\_pjsip will offer and accept connections from the peer.

##### dtls\_verify

Since: 12.7.0

This option only applies if *media\_encryption* is set to 'dtls'.

It can be one of the following values:

- `no` - meaning no verification is done.
- `fingerprint` - meaning to verify the remote fingerprint.
- `certificate` - meaning to verify the remote certificate.
- `yes` - meaning to verify both the remote fingerprint and certificate.

##### dtmf\_mode

Since: 12.2.0

This setting allows to choose the DTMF mode for endpoint communication.

- `rfc4733` - DTMF is sent out of band of the main audio stream. This supercedes the older *RFC-2833* used within the older 'chan\_sip'.
- `inband` - DTMF is sent as part of audio stream.
- `none` - DTMF is not sent or received.
- `info` - DTMF is sent as SIP INFO packets.
- `auto` - DTMF is sent as RFC 4733 if the other side supports it or as INBAND if not.
- `auto_info` - DTMF is sent as RFC 4733 if the other side supports it or as SIP INFO if not.

##### fax\_detect

Since: 12.0.0

This option can be set to send the session to the fax extension when a CNG tone is detected.

##### fax\_detect\_timeout

Since: 13.11.0

The option determines how many seconds into a call before the fax\_detect option is disabled for the call. Setting the value to zero disables the timeout.

##### follow\_early\_media\_fork

Since: 13.22.0, 15.5.0

On outgoing calls, if the UAS responds with different SDP attributes on subsequent 18X or 2XX responses (such as a port update) AND the To tag on the subsequent response is different than that on the previous one, follow it. This usually happens when the INVITE is forked to multiple UASs and more than one sends an SDP answer.

Note

This option must also be enabled in the 'system' section for it to take effect here.

##### follow\_redirect\_methods

Since: 20.18.0, 22.8.0, 23.2.0

This is a comma-delimited, case-insensitive list of SIP methods for which redirects are followed. When a redirect response is received for a SIP request, the redirect is only followed if the method is listed in this config option. For example 'MESSAGE'. Currently, only 'MESSAGE' is supported.

##### force\_avp

Since: 12.4.0

If set to 'yes', res\_pjsip will use the AVP, AVPF, SAVP, or SAVPF RTP profile for all media offers on outbound calls and media updates including those for DTLS-SRTP streams.

If set to 'no', res\_pjsip will use the respective RTP profile depending on configuration.

##### g726\_non\_standard

Since: 13.5.0

When set to "yes" and an endpoint negotiates g.726 audio then use g.726 for AAL2 packing order instead of what is recommended by RFC3551. Since this essentially replaces the underlying 'g726' codec with 'g726aal2' then 'g726aal2' needs to be specified in the endpoint's allowed codec list.

##### geoloc\_incoming\_call\_profile

Since: 16.28.0, 18.14.0, 19.6.0

This geolocation profile will be applied to all calls received by the channel driver from the remote endpoint before they're forwarded to the dialplan.

##### geoloc\_outgoing\_call\_profile

Since: 16.28.0, 18.14.0, 19.6.0

This geolocation profile will be applied to all calls received by the channel driver from the dialplan before they're forwarded the remote endpoint.

##### identify\_by

Since: 13.19.0, 15.2.0

Endpoints and AORs can be identified in multiple ways. This option is a comma separated list of methods the endpoint can be identified.

Note

This option controls both how an endpoint is matched for incoming traffic and also how an AOR is determined if a registration occurs. You must list at least one method that also matches for AORs or the registration will fail.

- `username` - Matches the endpoint or AOR ID based on the username and domain in the From header (or To header for AORs). If an exact match on both username and domain/realm fails, the match is retried with just the username.
- `auth_username` - Matches the endpoint or AOR ID based on the username and realm in the Authentication header. If an exact match on both username and domain/realm fails, the match is retried with just the username.

  Note

  This method of identification has some security considerations because an Authentication header is not present on the first message of a dialog when digest authentication is used. The client can't generate it until the server sends the challenge in a 401 response. Since Asterisk normally sends a security event when an incoming request can't be matched to an endpoint, using this method requires that the security event be deferred until a request is received with the Authentication header and only generated if the username doesn't result in a match. This may result in a delay before an attack is recognized. You can control how many unmatched requests are received from a single ip address before a security event is generated using the 'unidentified\_request' parameters in the "global" configuration object.
- `ip` - Matches the endpoint based on the source IP address.  
   This method of identification is not configured here but simply allowed by this configuration option. See the documentation for the 'identify' configuration section for more details on this method of endpoint identification.
- `header` - Matches the endpoint based on a configured SIP header value.  
   This method of identification is not configured here but simply allowed by this configuration option. See the documentation for the 'identify' configuration section for more details on this method of endpoint identification.
- `request_uri` - Matches the endpoint based on the configured SIP request uri.  
   This method of identification is not configured here but simply allowed by this configuration option.

##### ignore\_183\_without\_sdp

Since: 13.26.0, 16.3.0

Certain SS7 internetworking scenarios can result in a 183 to be generated for reasons other than early media. Forwarding this 183 can cause loss of ringback tone. This flag emulates the behavior of chan\_sip and prevents these 183 responses from being forwarded.

##### inband\_progress

Since: 12.0.0

If set to 'yes', chan\_pjsip will send a 183 Session Progress when told to indicate ringing and will immediately start sending ringing as audio.

If set to 'no', chan\_pjsip will send a 180 Ringing when told to indicate ringing and will NOT send it as audio.

##### incoming\_call\_offer\_pref

Since: 18.0.0

Based on this setting, a joint list of preferred codecs between those received in an incoming SDP offer (remote), and those specified in the endpoint's "allow" parameter (local) es created and is passed to the Asterisk core.

Note

This list will consist of only those codecs found in both lists.

- `local` - Include all codecs in the local list that are also in the remote list preserving the local order. (default).
- `local_first` - Include only the first codec in the local list that is also in the remote list.
- `remote` - Include all codecs in the remote list that are also in the local list preserving the remote order.
- `remote_first` - Include only the first codec in the remote list that is also in the local list.

##### incoming\_mwi\_mailbox

Since: 13.18.0, 14.7.0, 15.1.0

If an MWI NOTIFY is received *from* this endpoint, this mailbox will be used when notifying other modules of MWI status changes. If not set, incoming MWI NOTIFYs are ignored.

##### mailboxes

Since: 12.0.0

Asterisk will send unsolicited MWI NOTIFY messages to the endpoint when state changes happen for any of the specified mailboxes. More than one mailbox can be specified with a comma-delimited string. app\_voicemail mailboxes must be specified as mailbox@context; for example: mailboxes=6001@default. For mailboxes provided by external sources, such as through the res\_mwi\_external module, you must specify strings supported by the external system.

For endpoints that SUBSCRIBE for MWI, use the 'mailboxes' option in your AOR configuration.

##### max\_audio\_streams

Since: 15.0.0

This option enforces a limit on the maximum simultaneous negotiated audio streams allowed for the endpoint.

##### max\_video\_streams

Since: 15.0.0

This option enforces a limit on the maximum simultaneous negotiated video streams allowed for the endpoint.

##### media\_address

Since: 18.22.0, 20.7.0, 21.2.0

At the time of SDP creation, the IP address defined here will be used as the media address for individual streams in the SDP.

Note

Be aware that the 'external\_media\_address' option, set in Transport configuration, can also affect the final media address used in the SDP.

##### media\_encryption

Since: 12.2.0

- `no` - res\_pjsip will offer no encryption and allow no encryption to be setup.
- `sdes` - res\_pjsip will offer standard SRTP setup via in-SDP keys. Encrypted SIP transport should be used in conjunction with this option to prevent exposure of media encryption keys.
- `dtls` - res\_pjsip will offer DTLS-SRTP setup.

##### media\_encryption\_optimistic

Since: 13.1.0

This option only applies if *media\_encryption* is set to 'sdes' or 'dtls'.

##### media\_use\_received\_transport

Since: 12.4.0

If set to 'yes', res\_pjsip will use the received media transport.

If set to 'no', res\_pjsip will use the respective RTP profile depending on configuration.

##### message\_context

Since: 13.5.0

If specified, incoming MESSAGE requests will be routed to the indicated dialplan context. If no *message\_context* is specified, then the *context* setting is used.

##### named\_call\_group

Since: 12.2.0

Can be set to a comma separated list of case sensitive strings limited by supported line length.

##### named\_pickup\_group

Since: 12.2.0

Can be set to a comma separated list of case sensitive strings limited by supported line length.

##### notify\_early\_inuse\_ringing

Since: 13.17.0, 14.6.0

Control whether dialog-info subscriptions get 'early' state on Ringing when already INUSE.

##### outbound\_auth

Since: 12.2.0

This is a comma-delimited list of *auth* sections defined in *pjsip.conf* used to respond to outbound connection authentication challenges.

Note

Using the same auth section for inbound and outbound authentication is not recommended. There is a difference in meaning for an empty realm setting between inbound and outbound authentication uses. See the auth realm description for details.

##### outbound\_proxy

Since: 12.0.0

Proxy through which to send requests, a full SIP URI must be provided (default: ""). Consider adding \;lr for loose routing (to keep user@domain in the request URI).

##### outgoing\_call\_offer\_pref

Since: 18.0.0

Based on this setting, a joint list of preferred codecs between those received from the Asterisk core (remote), and those specified in the endpoint's "allow" parameter (local) is created and is used to create the outgoing SDP offer.

- `local` - Include all codecs in the local list that are also in the remote list preserving the local order.
- `local_merge` - Include all codecs in the local list preserving the local order.
- `local_first` - Include only the first codec in the local list.
- `remote` - Include all codecs in the remote list that are also in the local list preserving the remote order.
- `remote_merge` - Include all codecs in the local list preserving the remote order. (default)
- `remote_first` - Include only the first codec in the remote list that is also in the local list.

##### overlap\_context

Since: 18.17.0, 20.2.0

Dialplan context to use for overlap dialing extension matching. If not specified, the context configured for the endpoint will be used. If specified, the extensions/patterns in the specified context will be used for determining if a full number has been received from the endpoint.

##### permit

Since: 13.10.0

The value is a comma-delimited list of IP addresses. IP addresses may have a subnet mask appended. The subnet mask may be written in either CIDR or dotted-decimal notation. Separate the IP address and subnet mask with a slash ('/')

##### pickup\_group

Since: 12.2.0

Can be set to a comma separated list of numbers or ranges between the values of 0-63 (maximum of 64 groups).

##### preferred\_codec\_only

Since: 15.0.0

Respond to a SIP invite with the single most preferred codec rather than advertising all joint codec capabilities. This limits the other side's codec choice to exactly what we prefer.

Warning

This option has been deprecated in favor of 'incoming\_call\_offer\_pref'. Setting both options is unsupported.

##### record\_off\_feature

Since: 12.0.0

When an INFO request for one-touch recording arrives with a Record header set to "off", this feature will be enabled for the channel. The feature designated here can be any built-in or dynamic feature defined in features.conf.

Note

This setting has no effect if the endpoint's one\_touch\_recording option is disabled

##### record\_on\_feature

Since: 12.0.0

When an INFO request for one-touch recording arrives with a Record header set to "on", this feature will be enabled for the channel. The feature designated here can be any built-in or dynamic feature defined in features.conf.

Note

This setting has no effect if the endpoint's one\_touch\_recording option is disabled

##### redirect\_method

Since: 12.2.0

When a redirect is received from an endpoint there are multiple ways it can be handled. If this option is set to 'user' the user portion of the redirect target is treated as an extension within the dialplan and dialed using a Local channel. If this option is set to 'uri\_core' the target URI is returned to the dialing application which dials it using the PJSIP channel driver and endpoint originally used. If this option is set to 'uri\_pjsip' the redirect occurs within chan\_pjsip itself and is not exposed to the core at all. The 'uri\_pjsip' option has the benefit of being more efficient and also supporting multiple potential redirect targets. The con is that since redirection occurs within chan\_pjsip redirecting information is not forwarded and redirection can not be prevented.

- `user`
- `uri_core`
- `uri_pjsip`

##### refer\_blind\_progress

Since: 13.17.0, 14.6.0

Some SIP phones (Mitel/Aastra, Snom) expect a sip/frag "200 OK" after REFER has been accepted. If set to 'no' then asterisk will not send the progress details, but immediately will send "200 OK".

##### rewrite\_contact

Since: 12.0.0

On inbound SIP messages from this endpoint, the Contact header or an appropriate Record-Route header will be changed to have the source IP address and port. This option does not affect outbound messages sent to this endpoint. This option helps servers communicate with endpoints that are behind NATs. This option also helps reuse reliable transport connections such as TCP and TLS.

##### rpid\_immediate

Since: 13.4.0

When enabled, immediately send *180 Ringing* or *183 Progress* response messages to the caller if the connected line information is updated before the call is answered. This can send a *180 Ringing* response before the call has even reached the far end. The caller can start hearing ringback before the far end even gets the call. Many phones tend to grab the first connected line information and refuse to update the display if it changes. The first information is not likely to be correct if the call goes to an endpoint not under the control of this Asterisk box.

When disabled, a connected line update must wait for another reason to send a message with the connected line information to the caller before the call is answered. You can trigger the sending of the information by using an appropriate dialplan application such as *Ringing*.

##### rtcp\_mux

Since: 13.15.0, 14.4.0

With this option enabled, Asterisk will attempt to negotiate the use of the "rtcp-mux" attribute on all media streams. This will result in RTP and RTCP being sent and received on the same port. This shifts the demultiplexing logic to the application rather than the transport layer. This option is useful when interoperating with WebRTC endpoints since they mandate this option's use.

##### rtp\_keepalive

Since: 13.5.0

At the specified interval, Asterisk will send an RTP comfort noise frame. This may be useful for situations where Asterisk is behind a NAT or firewall and must keep a hole open in order to allow for media to arrive at Asterisk.

##### rtp\_port\_end

Since: 20.20.0, 22.10.0, 23.4.0

Defines the ending port number for a dedicated per-endpoint RTP port range, overriding the global rtp.conf setting. Must be used together with 'rtp\_port\_start'. When set to 0, the global rtp.conf range is used. The value must be greater than 'rtp\_port\_start' and between 1024 and 65535.

##### rtp\_port\_start

Since: 20.20.0, 22.10.0, 23.4.0

Defines the starting port number for a dedicated per-endpoint RTP port range, overriding the global rtp.conf setting. Must be used together with 'rtp\_port\_end'. When set to 0, the global rtp.conf range is used. The value must be between 1024 and 65535.

##### rtp\_timeout

Since: 13.5.0

This option configures the number of seconds without RTP (while off hold) before considering a channel as dead. When the number of seconds is reached the underlying channel is hung up. By default this option is set to 0, which means do not check.

##### rtp\_timeout\_hold

Since: 13.5.0

This option configures the number of seconds without RTP (while on hold) before considering a channel as dead. When the number of seconds is reached the underlying channel is hung up. By default this option is set to 0, which means do not check.

##### sdp\_owner

Since: 12.0.0

The username portion of an SDP origin to be used in the SDP 'o=' line. Note: If this option is left empty or set only to whitespace, it will automatically default to a hyphen ('-') to ensure compliance with RFC 8866.

##### sdp\_session

Since: 12.0.0

The session name to be used in the SDP 's=' line. Note: If this option is left empty or set only to whitespace, it will automatically default to a hyphen ('-') to ensure compliance with RFC 8866.

##### security\_mechanisms

Since: 21.0.0

This is a comma-delimited list of security mechanisms to use. Each security mechanism must be in the form defined by RFC 3329 section 2.2.

##### security\_negotiation

Since: 21.0.0

- `no`
- `mediasec`

##### set\_var

Since: 12.2.0

When a new channel is created using the endpoint set the specified variable(s) on that channel. For multiple channel variables specify multiple 'set\_var'(s).

##### srtp\_tag\_32

Since: 12.0.0

This option only applies if *media\_encryption* is set to 'sdes' or 'dtls'.

##### stir\_shaken

Since: 18.22.0, 20.7.0, 21.2.0

Enable STIR/SHAKEN support on this endpoint. On incoming INVITEs, the Identity header will be checked for validity. On outgoing INVITEs, an Identity header will be added.

##### stir\_shaken\_profile

Since: 16.26.0, 18.12.0, 19.4.0

A STIR/SHAKEN profile that is defined in stir\_shaken.conf. Contains several options and rules used for STIR/SHAKEN.

##### subscribe\_context

Since: 13.11.0

If specified, incoming SUBSCRIBE requests will be searched for the matching extension in the indicated context. If no *subscribe\_context* is specified, then the *context* setting is used.

##### suppress\_moh\_on\_sendonly

Since: 20.11.0, 21.6.0, 22.1.0

Normally, when one party in a call sends Asterisk an SDP with a "sendonly" or "inactive" attribute it means "hold" and causes Asterisk to start playing MOH back to the other party. This can be problematic if it happens at certain times, such as in a 183 Progress message, because the MOH will replace any early media you may be playing to the calling party. If you set this option to "yes" on an endpoint and the endpoint receives an SDP with "sendonly" or "inactive", Asterisk will NOT play MOH back to the other party.

Note

This doesn't just apply to 183 responses. MOH will be suppressed when the attribute appears in any SDP received including INVITEs, re-INVITES, and other responses.

##### suppress\_q850\_reason\_headers

Since: 13.23.0, 15.6.0

Some devices can't accept multiple Reason headers and get confused when both 'SIP' and 'Q.850' Reason headers are received. This option allows the 'Q.850' Reason header to be suppressed.

##### t38\_bind\_udptl\_to\_media\_address

Since: 16.22.0, 18.8.0

If media\_address is specified, this option causes the UDPTL instance to be bound to the specified ip address which causes the packets to be sent from that address.

##### t38\_udptl

Since: 12.0.0

If set to yes T.38 UDPTL support will be enabled, and T.38 negotiation requests will be accepted and relayed.

##### t38\_udptl\_ec

Since: 12.2.0

- `none` - No error correction should be used.
- `fec` - Forward error correction should be used.
- `redundancy` - Redundancy error correction should be used.

##### t38\_udptl\_ipv6

Since: 12.0.0

When enabled the UDPTL stack will use IPv6.

##### t38\_udptl\_maxdatagram

Since: 12.0.0

This option can be set to override the maximum datagram of a remote endpoint for broken endpoints.

##### t38\_udptl\_nat

Since: 12.0.0

When enabled the UDPTL stack will send UDPTL packets to the source address of received packets.

##### tenantid

Since: 18.25.0, 20.10.0, 21.5.0

Sets the tenant ID for this endpoint. When a channel is created, tenantid will be set to this value. It can be changed via dialplan later if needed.

##### timers

Since: 12.2.0

- `no`
- `yes`
- `required`
- `always`
- `forced` - Alias of always

##### timers\_min\_se

Since: 12.0.0

Minimum session timer expiration period. Time in seconds.

##### timers\_sess\_expires

Since: 12.0.0

Maximum session timer expiration period. Time in seconds.

##### tos\_audio

Since: 12.2.0

See https://docs.asterisk.org/Configuration/Channel-Drivers/IP-Quality-of-Service for more information about QoS settings

##### tos\_video

Since: 12.2.0

See https://docs.asterisk.org/Configuration/Channel-Drivers/IP-Quality-of-Service for more information about QoS settings

##### transport

Since: 12.0.0

This will *force* the endpoint to use the specified transport configuration to send SIP messages. You need to already know what kind of transport (UDP/TCP/IPv4/etc) the endpoint device will use.

Note

Not specifying a transport will select the first configured transport in *pjsip.conf* which is compatible with the URI we are trying to contact.

Warning

Transport configuration is not affected by reloads. In order to change transports, a full Asterisk restart is required

##### trust\_id\_inbound

Since: 12.0.0

This option determines whether Asterisk will accept identification from the endpoint from headers such as P-Asserted-Identity or Remote-Party-ID header. This option applies both to calls originating from the endpoint and calls originating from Asterisk. If 'no', the configured Caller-ID from pjsip.conf will always be used as the identity for the endpoint.

##### trust\_id\_outbound

Since: 12.0.0

This option determines whether res\_pjsip will send private identification information to the endpoint. If 'no', private Caller-ID information will not be forwarded to the endpoint. "Private" in this case refers to any method of restricting identification. Example: setting *callerid\_privacy* to any 'prohib' variation. Example: If *trust\_id\_inbound* is set to 'yes', the presence of a 'Privacy: id' header in a SIP request or response would indicate the identification provided in the request is private.

##### use\_avpf

Since: 12.0.0

If set to 'yes', res\_pjsip will use the AVPF or SAVPF RTP profile for all media offers on outbound calls and media updates and will decline media offers not using the AVPF or SAVPF profile.

If set to 'no', res\_pjsip will use the AVP or SAVP RTP profile for all media offers on outbound calls and media updates, and will decline media offers not using the AVP or SAVP profile.

##### webrtc

Since: 15.0.0

When set to "yes" this also enables the following values that are needed in order for basic WebRTC support to work: rtcp\_mux, use\_avpf, ice\_support, and use\_received\_transport. The following configuration settings also get defaulted as follows:

media\_encryption=dtls

dtls\_auto\_generate\_cert=yes (if dtls\_cert\_file is not set)

dtls\_verify=fingerprint

dtls\_setup=actpass

### [auth]: Authentication type

### Since

12.0.0

Authentication objects hold the authentication information for use by other objects such as 'endpoints' or 'registrations'. This also allows for multiple objects to use a single auth object. See the 'auth\_type' config option for security mechanism choices.

Note

See the link below for detailed discussion of this object especially concerning realms and digest hash algorithms. https://docs.asterisk.org/Configuration/Channel-Drivers/SIP/Configuring-res\_pjsip/PJSIP-Authentication

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| [auth\_type](#auth_type) | Custom | userpass | false | Authentication type | 12.0.0 |
| [md5\_cred](#md5_cred) | Custom |  | false | MD5 Hash used for authentication. (deprecated) | 12.0.0 |
| nonce\_lifetime | Unsigned Integer | 32 | false | Lifetime of a nonce associated with this authentication config. | 12.0.0 |
| oauth\_clientid | String |  | false | OAuth 2.0 application's client id | 17.0.0 |
| oauth\_secret | String |  | false | OAuth 2.0 application's secret | 17.0.0 |
| [password](#password) | String |  | false | Plain text password used for authentication. | 12.0.0 |
| [password\_digest](#password_digest) | Custom |  | false | One or more pre-computed hashes used for authentication. | 20.12.0, 21.7.0, 22.2.0 |
| [realm](#realm) | String |  | false | SIP realm for endpoint | 12.0.0 |
| refresh\_token | String |  | false | OAuth 2.0 refresh token | 17.0.0 |
| [supported\_algorithms\_uac](#supported_algorithms_uac) | Custom |  | false | Comma separated list of algorithms to support when this auth is used as a UAC | 20.12.0, 21.7.0, 22.2.0 |
| [supported\_algorithms\_uas](#supported_algorithms_uas) | Custom |  | false | Comma separated list of algorithms to support when this auth is used as a UAS | 20.12.0, 21.7.0, 22.2.0 |
| type | None |  | false | Must be 'auth' | 12.0.0 |
| username | String |  | false | Username to use for account | 12.0.0 |

#### Configuration Option Descriptions

##### auth\_type

Since: 12.0.0

If set to 'google\_oauth' then we'll read from the refresh\_token/oauth\_clientid/oauth\_secret parameters. If set to 'digest' then we'll read from the 'password' and/or 'password\_digest' parameters. The older 'md5' and 'userpass' values are deprecated and converted to 'digest'.

- `userpass` - Deprecated. Use 'digest'.
- `md5` - Deprecated. Use 'digest'.
- `google_oauth` - If selected, the 'refresh\_token', 'oauth\_clientid' and 'oauth\_secret' parameters must be provided.
- `digest` - If selected, the 'password' and/or one or more 'password\_digest' parameters must be provided.

##### md5\_cred

Since: 12.0.0

Use the 'password\_digest' parameter instead. If supplied, a 'password\_digest' parameter will be created for it.

##### password

Since: 12.0.0

Only used when auth\_type is 'digest'.

##### password\_digest

Since: 20.12.0, 21.7.0, 22.2.0

Only used when auth\_type is 'digest'. As an alternative to specifying a plain text password, you can specify one or more pre-computed digests separated by commas.

'password\_digest= [,]...'

- `<digest-spec>` - :
- `<hash-algorithm>` - One of the supported hash algorithms which currently are  
   You can see the current list by running the CLI command 'pjproject show buildopts'.

  - `MD5` - Supported by all versions of OpenSSL and pjproject
  - `SHA-256` - Supported by OpenSSL versions >> 1.0.0 and pjproject versions >= 2.15.1
  - `SHA-512-256` - Supported by OpenSSL versions >= 1.1.1 and pjproject versions >= 2.15.1
- `<hashed-credential>` - The result of passing the following string through the selected hash algorithm: '::'  
   You can create the hash by piping the string into the appropriate hash/checksum program. See the description for the 'realm' parameter for info on how to set it.

Example:

```
$ echo -n "myname:myrealm:mypassword" | openssl dgst -md5
MD5(stdin)= dce9ccd0a69e3ef90d8b9bf725053e78
```

You would then set:  

Example:

```
password_digest = md5:dce9ccd0a69e3ef90d8b9bf725053e78
```

##### realm

Since: 12.0.0

For incoming authentication (asterisk is the UAS), this is the realm to be sent on WWW-Authenticate headers. If not specified, the *global* object's **default\_realm** will be used.

For outgoing authentication (asterisk is the UAC), this must either be the realm the server is expected to send, or left blank or contain a single '\*' to automatically use the realm sent by the server. If you have multiple auth objects for an endpoint, the realm is also used to match the auth object to the realm the server sent.

Note

Using the same auth section for inbound and outbound authentication is not recommended. There is a difference in meaning for an empty realm setting between inbound and outbound authentication uses.

Note

If more than one auth object with the same realm or more than one wildcard auth object is associated to an endpoint, only the first one of each defined on the endpoint will be used.

##### supported\_algorithms\_uac

Since: 20.12.0, 21.7.0, 22.2.0

Valid values:

- `md5` - Supported by all versions of OpenSSL and pjproject
- `sha-256` - Supported by all versions of OpenSSL but only pjproject versions > 2.14.1
- `sha-512-256` - Supported by OpenSSL versions >= 1.1.1 and pjproject versions > 2.14.1  
   The default may be specified by the 'default\_auth\_algorithms\_uac' parameter in the global object. If that's not specified, the default is "MD5".

##### supported\_algorithms\_uas

Since: 20.12.0, 21.7.0, 22.2.0

Valid values:

- `md5` - Supported by all versions of OpenSSL and pjproject
- `sha-256` - Supported by all versions of OpenSSL but only pjproject versions > 2.14.1
- `sha-512-256` - Supported by OpenSSL versions >= 1.1.1 and pjproject versions > 2.14.1  
   The default may be specified by the 'default\_auth\_algorithms\_uas' parameter in the global object. If that's not specified, the default is "MD5".

### [domain\_alias]: Domain Alias

### Since

13.20.0, 15.3.0

Signifies that a domain is an alias. If the domain on a session is not found to match an AoR then this object is used to see if we have an alias for the AoR to which the endpoint is binding. This objects name as defined in configuration should be the domain alias and a config option is provided to specify the domain to be aliased.

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| domain | String |  | false | Domain to be aliased | 12.0.0 |
| type | None |  | false | Must be of type 'domain\_alias'. | 12.0.0 |

### [transport]: SIP Transport

### Since

13.8.0

*Transports*

There are different transports and protocol derivatives supported by 'res\_pjsip'. They are in order of preference: UDP, TCP, and WebSocket (WS).

Note

Changes to transport configuration in pjsip.conf will only be effected on a complete restart of Asterisk. A module reload will not suffice.

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| [allow\_reload](#allow_reload) | Boolean | no | false | Allow this transport to be reloaded. | 13.8.0 |
| [allow\_wildcard\_certs](#allow_wildcard_certs) | Custom |  | false | Allow use of wildcards in certificates (TLS ONLY) | 16.28.0, 18.14.0, 19.6.0 |
| async\_operations | Unsigned Integer | 1 | false | Number of simultaneous Asynchronous Operations, can no longer be set, always set to 1 | 12.0.0 |
| bind | Custom |  | false | IP Address and optional port to bind to for this transport | 12.2.0 |
| ca\_list\_file | Custom |  | false | File containing a list of certificates to read (TLS ONLY, not WSS) | 13.8.0 |
| ca\_list\_path | Custom |  | false | Path to directory containing a list of certificates to read (TLS ONLY, not WSS) | 13.8.0 |
| [cert\_file](#cert_file) | Custom |  | false | Certificate file for endpoint (TLS ONLY, not WSS) | 13.8.0 |
| [cipher](#cipher) | Custom |  | false | Preferred cryptography cipher names (TLS ONLY, not WSS) | 12.2.0 |
| [cos](#cos) | Unsigned Integer | 0 | false | Enable COS for the signalling sent over this transport | 12.0.0 |
| domain | String |  | false | Domain the transport comes from | 12.0.0 |
| [external\_media\_address](#external_media_address) | String |  | false | External IP address to use in RTP handling | 12.0.0 |
| external\_signaling\_address | String |  | false | External address for SIP signalling | 12.0.0 |
| [external\_signaling\_hostname](#external_signaling_hostname) | String |  | false | Value to use in SIP Contact and Via headers as hostname | 20.21.0, 22.11.0, 23.5.0 |
| external\_signaling\_port | Unsigned Integer | 0 | false | External port for SIP signalling | 12.0.0 |
| [local\_net](#local_net) | Custom |  | false | Network to consider local (used for NAT purposes). | 12.2.0 |
| [method](#method) | Custom |  | false | Method of SSL transport (TLS ONLY, not WSS) | 12.2.0 |
| password | String |  | false | Password required for transport | 12.0.0 |
| [priv\_key\_file](#priv_key_file) | Custom |  | false | Private key file (TLS ONLY, not WSS) | 13.8.0 |
| [protocol](#protocol) | Custom | udp | false | Protocol to use for SIP traffic | 12.2.0 |
| require\_client\_cert | Custom |  | false | Require client certificate (TLS ONLY, not WSS) | 12.2.0 |
| [symmetric\_transport](#symmetric_transport) | Boolean | no | false | Use the same transport for outgoing requests as incoming ones. | 13.15.0, 14.4.0 |
| [tcp\_keepalive\_enable](#tcp_keepalive_enable) | Boolean | no | false | Enable TCP keepalive | 18.23.0, 20.8.0, 21.3.0 |
| [tcp\_keepalive\_idle\_time](#tcp_keepalive_idle_time) | Integer | 30 | false | Idle time before the first TCP keepalive probe is sent | 18.23.0, 20.8.0, 21.3.0 |
| [tcp\_keepalive\_interval\_time](#tcp_keepalive_interval_time) | Integer | 1 | false | Interval between TCP keepalive probes | 18.23.0, 20.8.0, 21.3.0 |
| [tcp\_keepalive\_probe\_count](#tcp_keepalive_probe_count) | Integer | 5 | false | Maximum number of TCP keepalive probes | 18.23.0, 20.8.0, 21.3.0 |
| [tos](#tos) | Custom | 0 | false | Enable TOS for the signalling sent over this transport | 12.2.0 |
| type | Custom |  | false | Must be of type 'transport'. | 13.8.0 |
| verify\_client | Custom |  | false | Require verification of client certificate (TLS ONLY, not WSS) | 12.2.0 |
| verify\_server | Custom |  | false | Require verification of server certificate (TLS ONLY, not WSS) | 12.2.0 |
| [websocket\_write\_timeout](#websocket_write_timeout) | Integer | 100 | false | The timeout (in milliseconds) to set on WebSocket connections. | 11.11.0, 12.4.0 |

#### Configuration Option Descriptions

##### allow\_reload

Since: 13.8.0

Allow this transport to be reloaded when res\_pjsip is reloaded. This option defaults to "no" because reloading a transport may disrupt in-progress calls.

##### allow\_wildcard\_certs

Since: 16.28.0, 18.14.0, 19.6.0

In combination with verify\_server, when enabled allow use of wildcards, i.e. '*.' in certs for common,and subject alt names of type DNS for TLS transport types. Names must start with the wildcard. Partial wildcards, e.g. 'f*.example.com' and 'foo.*.com' are not allowed. As well, names only match against a single level meaning '*.example.com' matches 'foo.example.com', but not 'foo.bar.example.com'.

##### cert\_file

Since: 13.8.0

A path to a .crt or .pem file can be provided. However, only the certificate is read from the file, not the private key. The 'priv\_key\_file' option must supply a matching key file. The certificate file can be reloaded if the filename in configuration remains unchanged.

##### cipher

Since: 12.2.0

Comma separated list of cipher names or numeric equivalents. Numeric equivalents can be either decimal or hexadecimal (0xX).

There are many cipher names. Use the CLI command 'pjsip list ciphers' to see a list of cipher names available for your installation. See link for more:

http://www.openssl.org/docs/apps/ciphers.html#CIPHER\_SUITE\_NAMES

##### cos

Since: 12.0.0

See 'https://docs.asterisk.org/Configuration/Channel-Drivers/IP-Quality-of-Service' for more information on this parameter.

Note

This option does not apply to the *ws* or the *wss* protocols.

##### external\_media\_address

Since: 12.0.0

When a request or response is sent out, if the destination of the message is outside the IP network defined in the option 'localnet', and the media address in the SDP is within the localnet network, then the media address in the SDP will be rewritten to the value defined for 'external\_media\_address'.

##### external\_signaling\_hostname

Since: 20.21.0, 22.11.0, 23.5.0

When set, this value is used in the SIP Contact and Via headers of outgoing messages instead of the automatically determined IP address. This is useful when a remote SIP endpoint requires a fully qualified domain name in these headers rather than an IP address. No validation is performed on the provided value. This option is mutually exclusive with 'external\_signaling\_address' and both cannot be set simultaneously. If not set, existing behavior using 'external\_signaling\_address' is preserved.

##### local\_net

Since: 12.2.0

This must be in CIDR or dotted decimal format with the IP and mask separated with a slash ('/').

##### method

Since: 12.2.0

The availability of each of these options is dependent on the version and configuration of the underlying PJSIP library.

- `default` - The default as defined by PJSIP. This is currently TLSv1, but may change with future releases.
- `unspecified` - This option is equivalent to setting 'default'
- `tlsv1`
- `tlsv1_1`
- `tlsv1_2`
- `tlsv1_3`
- `sslv2`
- `sslv3`
- `sslv23`

##### priv\_key\_file

Since: 13.8.0

A path to a key file can be provided. The private key file can be reloaded if the filename in configuration remains unchanged.

##### protocol

Since: 12.2.0

- `udp`
- `tcp`
- `tls`
- `ws`
- `wss`
- `flow`

##### symmetric\_transport

Since: 13.15.0, 14.4.0

When a request from a dynamic contact comes in on a transport with this option set to 'yes', the transport name will be saved and used for subsequent outgoing requests like OPTIONS, NOTIFY and INVITE. It's saved as a contact uri parameter named 'x-ast-txp' and will display with the contact uri in CLI, AMI, and ARI output. On the outgoing request, if a transport wasn't explicitly set on the endpoint AND the request URI is not a hostname, the saved transport will be used and the 'x-ast-txp' parameter stripped from the outgoing packet.

##### tcp\_keepalive\_enable

Since: 18.23.0, 20.8.0, 21.3.0

When set to 'yes', TCP keepalive messages are sent to verify that the endpoint is still reachable. This can help detect dead TCP connections in environments where connections may be silently dropped (e.g., NAT timeouts).

##### tcp\_keepalive\_idle\_time

Since: 18.23.0, 20.8.0, 21.3.0

Specifies the amount of time in seconds that the connection must be idle before the first TCP keepalive probe is sent. An idle connection is defined as a connection in which no data has been sent or received by the application.

##### tcp\_keepalive\_interval\_time

Since: 18.23.0, 20.8.0, 21.3.0

Specifies the interval in seconds between individual TCP keepalive probes, once the first probe is sent. This interval is used for subsequent probes if the peer does not respond to the previous probe.

##### tcp\_keepalive\_probe\_count

Since: 18.23.0, 20.8.0, 21.3.0

Specifies the maximum number of TCP keepalive probes to send before considering the connection dead and notifying the application. If the peer does not respond after this many probes, the connection is considered broken.

##### tos

Since: 12.2.0

See 'https://docs.asterisk.org/Configuration/Channel-Drivers/IP-Quality-of-Service' for more information on this parameter.

Note

This option does not apply to the *ws* or the *wss* protocols.

##### websocket\_write\_timeout

Since: 11.11.0, 12.4.0

If a websocket connection accepts input slowly, the timeout for writes to it can be increased to keep it from being disconnected. Value is in milliseconds.

### [contact]: A way of creating an aliased name to a SIP URI

Contacts are a way to hide SIP URIs from the dialplan directly. They are also used to make a group of contactable parties when in use with 'AoR' lists.

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| [authenticate\_qualify](#authenticate_qualify) | Boolean | no | false | Authenticates a qualify challenge response if needed |  |
| [call\_id](#call_id) | String |  | false | Call-ID header from registration. |  |
| [endpoint](#endpoint) | String |  | false | Endpoint name |  |
| [expiration\_time](#expiration_time) | Custom |  | false | Time to keep alive a contact |  |
| [outbound\_proxy](#outbound_proxy) | String |  | false | Outbound proxy used when sending OPTIONS request |  |
| path | String |  | false | Stored Path vector for use in Route headers on outgoing requests. |  |
| [prune\_on\_boot](#prune_on_boot) | Boolean | no | false | A contact that cannot survive a restart/boot. |  |
| [qualify\_2xx\_only](#qualify_2xx_only) | Boolean | no | false | Only qualify contact if OPTIONS request returns 2XX |  |
| [qualify\_frequency](#qualify_frequency) | Unsigned Integer | 0 | false | Interval at which to qualify a contact |  |
| [qualify\_timeout](#qualify_timeout) | Double | 3.0 | false | Timeout for qualify |  |
| [reg\_server](#reg_server) | String |  | false | Asterisk Server name |  |
| type | None |  | false | Must be of type 'contact'. |  |
| uri | String |  | false | SIP URI to contact peer |  |
| [user\_agent](#user_agent) | String |  | false | User-Agent header from registration. |  |
| [via\_addr](#via_addr) | String |  | false | IP-address of the last Via header from registration. |  |
| [via\_port](#via_port) | Unsigned Integer | 0 | false | IP-port of the last Via header from registration. |  |

#### Configuration Option Descriptions

##### authenticate\_qualify

If true and a qualify request receives a challenge response then authentication is attempted before declaring the contact available.

Note

This option does nothing as we will always complete the challenge response authentication if the qualify request is challenged.

##### call\_id

The Call-ID header is automatically stored based on data present in incoming SIP REGISTER requests and is not intended to be configured manually.

##### endpoint

The name of the endpoint this contact belongs to

##### expiration\_time

Time to keep alive a contact. String style specification.

##### outbound\_proxy

If set the provided URI will be used as the outbound proxy when an OPTIONS request is sent to a contact for qualify purposes.

##### prune\_on\_boot

The option is set if the incoming SIP REGISTER contact is rewritten on a reliable transport and is not intended to be configured manually.

##### qualify\_2xx\_only

If true only mark a contact as available if the qualify OPTIONS request receives a 2XX response.

##### qualify\_frequency

Interval between attempts to qualify the contact for reachability. If '0' never qualify. Time in seconds.

##### qualify\_timeout

If the contact doesn't respond to the OPTIONS request before the timeout, the contact is marked unavailable. This includes time spent performing any required DNS lookup(s) prior to sending the OPTIONS. If '0' no timeout. Time in fractional seconds.

##### reg\_server

Asterisk Server name on which SIP endpoint registered.

##### user\_agent

The User-Agent is automatically stored based on data present in incoming SIP REGISTER requests and is not intended to be configured manually.

##### via\_addr

The last Via header should contain the address of UA which sent the request. The IP-address of the last Via header is automatically stored based on data present in incoming SIP REGISTER requests and is not intended to be configured manually.

##### via\_port

The IP-port of the last Via header is automatically stored based on data present in incoming SIP REGISTER requests and is not intended to be configured manually.

### [aor]: The configuration for a location of an endpoint

### Since

13.35.0, 16.12.0, 17.6.0

An AoR is what allows Asterisk to contact an endpoint via res\_pjsip. If no AoRs are specified, an endpoint will not be reachable by Asterisk. Beyond that, an AoR has other uses within Asterisk, such as inbound registration.

An 'AoR' is a way to allow dialing a group of 'Contacts' that all use the same 'endpoint' for calls.

This can be used as another way of grouping a list of contacts to dial rather than specifying them each directly when dialing via the dialplan. This must be used in conjunction with the 'PJSIP\_DIAL\_CONTACTS'.

Registrations: For Asterisk to match an inbound registration to an endpoint, the AoR object name must match the user portion of the SIP URI in the "To:" header of the inbound SIP registration. That will usually be equivalent to the "user name" set in your hard or soft phones configuration.

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| [authenticate\_qualify](#authenticate_qualify) | Boolean | no | false | Authenticates a qualify challenge response if needed | 12.0.0 |
| [contact](#contact) | Custom |  | false | Permanent contacts assigned to AoR | 12.2.0 |
| default\_expiration | Unsigned Integer | 3600 | false | Default expiration time in seconds for contacts that are dynamically bound to an AoR. | 12.0.0 |
| [mailboxes](#mailboxes) | String |  | false | Allow subscriptions for the specified mailbox(es) | 12.0.0 |
| [max\_contacts](#max_contacts) | Unsigned Integer | 0 | false | Maximum number of contacts that can bind to an AoR | 12.0.0 |
| [maximum\_expiration](#maximum_expiration) | Unsigned Integer | 7200 | false | Maximum time to keep an AoR | 12.0.0 |
| [minimum\_expiration](#minimum_expiration) | Unsigned Integer | 60 | false | Minimum keep alive time for an AoR | 12.0.0 |
| [outbound\_proxy](#outbound_proxy) | String |  | false | Outbound proxy used when sending OPTIONS request | 12.0.0 |
| [qualify\_2xx\_only](#qualify_2xx_only) | Boolean | no | false | Only qualify contact if OPTIONS request returns 2XX | 20.12.0, 21.7.0, 22.2.0 |
| [qualify\_frequency](#qualify_frequency) | Unsigned Integer | 0 | false | Interval at which to qualify an AoR | 12.0.0 |
| [qualify\_timeout](#qualify_timeout) | Double | 3.0 | false | Timeout for qualify | 13.4.0 |
| [remove\_existing](#remove_existing) | Boolean | no | false | Determines whether new contacts replace existing ones. | 12.0.0 |
| [remove\_unavailable](#remove_unavailable) | Boolean | no | false | Determines whether new contacts should replace unavailable ones. | 16.22.0, 18.8.0 |
| [support\_path](#support_path) | Boolean | no | false | Enables Path support for REGISTER requests and Route support for other requests. | 12.1.0 |
| type | None |  | false | Must be of type 'aor'. | 12.0.0 |
| voicemail\_extension | Custom |  | false | The voicemail extension to send in the NOTIFY Message-Account header | 13.9.0 |

#### Configuration Option Descriptions

##### authenticate\_qualify

Since: 12.0.0

If true and a qualify request receives a challenge response then authentication is attempted before declaring the contact available.

Note

This option does nothing as we will always complete the challenge response authentication if the qualify request is challenged.

##### contact

Since: 12.2.0

Contacts specified will be called whenever referenced by 'chan\_pjsip'.

Use a separate "contact=" entry for each contact required. Contacts are specified using a SIP URI.

##### mailboxes

Since: 12.0.0

This option applies when an external entity subscribes to an AoR for Message Waiting Indications. The mailboxes specified will be subscribed to. More than one mailbox can be specified with a comma-delimited string. app\_voicemail mailboxes must be specified as mailbox@context; for example: mailboxes=6001@default. For mailboxes provided by external sources, such as through the res\_mwi\_external module, you must specify strings supported by the external system.

For endpoints that cannot SUBSCRIBE for MWI, you can set the 'mailboxes' option in your endpoint configuration section to enable unsolicited MWI NOTIFYs to the endpoint.

##### max\_contacts

Since: 12.0.0

Maximum number of contacts that can associate with this AoR. This value does not affect the number of contacts that can be added with the "contact" option. It only limits contacts added through external interaction, such as registration.

Note

The *rewrite\_contact* option registers the source address as the contact address to help with NAT and reusing connection oriented transports such as TCP and TLS. Unfortunately, refreshing a registration may register a different contact address and exceed *max\_contacts*. The *remove\_existing* and *remove\_unavailable* options can help by removing either the soonest to expire or unavailable contact(s) over *max\_contacts* which is likely the old *rewrite\_contact* contact source address being refreshed.

Note

This should be set to '1' and *remove\_existing* set to 'yes' if you wish to stick with the older 'chan\_sip' behaviour.

##### maximum\_expiration

Since: 12.0.0

Maximum time to keep a peer with explicit expiration. Time in seconds.

##### minimum\_expiration

Since: 12.0.0

Minimum time to keep a peer with an explicit expiration. Time in seconds.

##### outbound\_proxy

Since: 12.0.0

If set the provided URI will be used as the outbound proxy when an OPTIONS request is sent to a contact for qualify purposes.

##### qualify\_2xx\_only

Since: 20.12.0, 21.7.0, 22.2.0

If true only mark a contact as available if the qualify OPTIONS request receives a 2XX response.

##### qualify\_frequency

Since: 12.0.0

Interval between attempts to qualify the AoR for reachability. If '0' never qualify. Time in seconds.

##### qualify\_timeout

Since: 13.4.0

If the contact doesn't respond to the OPTIONS request before the timeout, the contact is marked unavailable. This includes time spent performing any required DNS lookup(s) prior to sending the OPTIONS. If '0' no timeout. Time in fractional seconds.

##### remove\_existing

Since: 12.0.0

On receiving a new registration to the AoR should it remove enough existing contacts not added or updated by the registration to satisfy *max\_contacts*? Any removed contacts will expire the soonest.

Note

The *rewrite\_contact* option registers the source address as the contact address to help with NAT and reusing connection oriented transports such as TCP and TLS. Unfortunately, refreshing a registration may register a different contact address and exceed *max\_contacts*. The *remove\_existing* option can help by removing the soonest to expire contact(s) over *max\_contacts* which is likely the old *rewrite\_contact* contact source address being refreshed.

Note

This should be set to 'yes' and *max\_contacts* set to '1' if you wish to stick with the older 'chan\_sip' behaviour.

##### remove\_unavailable

Since: 16.22.0, 18.8.0

The effect of this setting depends on the setting of *remove\_existing*.

If *remove\_existing* is set to 'no' (default), setting remove\_unavailable to 'yes' will remove only unavailable contacts that exceed \_max\_contacts\_to allow an incoming REGISTER to complete sucessfully.

If *remove\_existing* is set to 'yes', setting remove\_unavailable to 'yes' will prioritize unavailable contacts for removal instead of just removing the contact that expires the soonest.

Note

See *remove\_existing* and *max\_contacts* for further information about how these 3 settings interact.

##### support\_path

Since: 12.1.0

When this option is enabled, the Path headers in register requests will be saved and its contents will be used in Route headers for outbound out-of-dialog requests and in Path headers for outbound 200 responses. Path support will also be indicated in the Supported header.

### [system]: Options that apply to the SIP stack as well as other system-wide settings

### Since

12.2.0

The settings in this section are global. In addition to being global, the values will not be re-evaluated when a reload is performed. This is because the values must be set before the SIP stack is initialized. The only way to reset these values is to either restart Asterisk, or unload res\_pjsip.so and then load it again.

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| [accept\_multiple\_sdp\_answers](#accept_multiple_sdp_answers) | Boolean | no | false | Follow SDP forked media when To tag is the same | 13.22.0, 15.5.0 |
| compact\_headers | Boolean | no | false | Use the short forms of common SIP header names. | 12.0.0 |
| [disable\_rport](#disable_rport) | Boolean | no | false | Disable the use of rport in outgoing requests. | 13.35.0, 16.12.0, 17.6.0 |
| [disable\_tcp\_switch](#disable_tcp_switch) | Boolean | yes | false | Disable automatic switching from UDP to TCP transports. | 13.1.0 |
| [follow\_early\_media\_fork](#follow_early_media_fork) | Boolean | yes | false | Follow SDP forked media when To tag is different | 13.22.0, 15.5.0 |
| taskpool\_auto\_increment | Unsigned Integer | 1 | false | The amount by which the number of taskprocessors is incremented when necessary. | 23.2.0, 22.8.0, 20.18.0 |
| taskpool\_idle\_timeout | Unsigned Integer | 60 | false | Number of seconds before an idle taskprocessor should be disposed of. | 23.2.0, 22.8.0, 20.18.0 |
| taskpool\_initial\_size | Unsigned Integer | 4 | false | Initial number of taskprocessors in the res\_pjsip taskpool. | 23.2.0, 22.8.0, 20.18.0 |
| taskpool\_max\_size | Unsigned Integer | 50 | false | Maximum number of taskprocessors in the res\_pjsip taskpool. A value of 0 indicates no maximum. | 23.2.0, 22.8.0, 20.18.0 |
| taskpool\_minimum\_size | Unsigned Integer | 4 | false | Minimum number of taskprocessors in the res\_pjsip taskpool. | 23.2.0, 22.8.0, 20.18.0 |
| threadpool\_auto\_increment | Unsigned Integer | 1 | false | The amount by which the number of threads is incremented when necessary. Deprecated in favor of taskpool\_auto\_increment. | 12.0.0 |
| threadpool\_idle\_timeout | Unsigned Integer | 60 | false | Number of seconds before an idle taskprocessor should be disposed of. Deprecated in favor of taskpool\_idle\_timeout. | 12.0.0 |
| threadpool\_initial\_size | Unsigned Integer | 4 | false | Initial number of threads in the res\_pjsip taskpool. Deprecated in favor of taskpool\_initial\_size. | 12.0.0 |
| threadpool\_max\_size | Unsigned Integer | 50 | false | Maximum number of taskprocessors in the res\_pjsip taskpool. A value of 0 indicates no maximum. Deprecated in favor of taskpool\_max\_size. | 13.7.0 |
| [timer\_b](#timer_b) | Unsigned Integer | 32000 | false | Set transaction timer B value (milliseconds). | 12.0.0 |
| [timer\_t1](#timer_t1) | Unsigned Integer | 500 | false | Set transaction timer T1 value (milliseconds). | 12.0.0 |
| type | None |  | false | Must be of type 'system' UNLESS the object name is 'system'. | 12.0.0 |

#### Configuration Option Descriptions

##### accept\_multiple\_sdp\_answers

Since: 13.22.0, 15.5.0

On outgoing calls, if the UAS responds with different SDP attributes on non-100rel 18X or 2XX responses (such as a port update) AND the To tag on the subsequent response is the same as that on the previous one, process the updated SDP.

Note

This option must also be enabled on endpoints that require this functionality.

##### disable\_rport

Since: 13.35.0, 16.12.0, 17.6.0

Remove "rport" parameter from the outgoing requests.

##### disable\_tcp\_switch

Since: 13.1.0

Disable automatic switching from UDP to TCP transports if outgoing request is too large. See RFC 3261 section 18.1.1.

##### follow\_early\_media\_fork

Since: 13.22.0, 15.5.0

On outgoing calls, if the UAS responds with different SDP attributes on subsequent 18X or 2XX responses (such as a port update) AND the To tag on the subsequent response is different than that on the previous one, follow it.

Note

This option must also be enabled on endpoints that require this functionality.

##### timer\_b

Since: 12.0.0

Timer B determines the maximum amount of time to wait after sending an INVITE request before terminating the transaction. It is recommended that this be set to 64 \* Timer T1, but it may be set higher if desired. For more information on this timer, see RFC 3261, Section 17.1.1.1.

##### timer\_t1

Since: 12.0.0

Timer T1 is the base for determining how long to wait before retransmitting requests that receive no response when using an unreliable transport (e.g. UDP). For more information on this timer, see RFC 3261, Section 17.1.1.1.

### [global]: Options that apply globally to all SIP communications

### Since

12.0.0

The settings in this section are global. Unlike options in the 'system' section, these options can be refreshed by performing a reload.

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| [all\_codecs\_on\_empty\_reinvite](#all_codecs_on_empty_reinvite) | Boolean | no | false | If we should return all codecs on re-INVITE without SDP | 16.30.0, 18.16.0, 19.8.0, 20.1.0 |
| [allow\_sending\_180\_after\_183](#allow_sending_180_after_183) | Boolean | no | false | Allow 180 after 183 | 16.26.0, 18.12.0, 19.4.0 |
| contact\_expiration\_check\_interval | Unsigned Integer | 30 | false | The interval (in seconds) to check for expired contacts. | 13.9.0 |
| debug | String | no | false | Enable/Disable SIP debug logging. Valid options include yes, no, or a host address | 13.3.0 |
| [default\_auth\_algorithms\_uac](#default_auth_algorithms_uac) | String | MD5 | false | List of default authentication algorithms to support when Asterisk is UAC | 20.12.0, 21.7.0, 22.2.0 |
| [default\_auth\_algorithms\_uas](#default_auth_algorithms_uas) | String | MD5 | false | List of default authentication algorithms to support when Asterisk is UAS | 20.12.0, 21.7.0, 22.2.0 |
| default\_from\_user | String | asterisk | false | When Asterisk generates an outgoing SIP request, the From header username will be set to this value if there is no better option (such as CallerID) to be used. | 13.6.0 |
| default\_outbound\_endpoint | String | default\_outbound\_endpoint | false | Endpoint to use when sending an outbound request to a URI without a specified endpoint. | 13.3.0 |
| default\_realm | String | asterisk | false | When Asterisk generates a challenge, the digest realm will be set to this value if there is no better option (such as auth/realm) to be used. | 13.10.0 |
| default\_voicemail\_extension | String |  | false | The voicemail extension to send in the NOTIFY Message-Account header if not specified on endpoint or aor | 13.9.0 |
| [disable\_multi\_domain](#disable_multi_domain) | Boolean | no | false | Disable Multi Domain support | 13.12.0, 14.1.0 |
| [endpoint\_identifier\_order](#endpoint_identifier_order) | String | ip,username,anonymous | false | The order by which endpoint identifiers are processed and checked. Identifier names are usually derived from and can be found in the endpoint identifier module itself (res\_pjsip\_endpoint\_identifier\_\*). You can use the CLI command "pjsip show identifiers" to see the identifiers currently available. | 13.3.0 |
| [ignore\_uri\_user\_options](#ignore_uri_user_options) | Boolean | no | false | Enable/Disable ignoring SIP URI user field options. | 13.12.0, 14.1.0 |
| keep\_alive\_interval | Unsigned Integer | 90 | false | The interval (in seconds) to send keepalives to active connection-oriented transports. | 13.3.0 |
| max\_forwards | Unsigned Integer | 70 | false | Value used in Max-Forwards header for SIP requests. | 13.3.0 |
| max\_initial\_qualify\_time | Unsigned Integer | 0 | false | The maximum amount of time from startup that qualifies should be attempted on all contacts. If greater than the qualify\_frequency for an aor, qualify\_frequency will be used instead. | 13.4.0 |
| [mwi\_disable\_initial\_unsolicited](#mwi_disable_initial_unsolicited) | Boolean | no | false | Enable/Disable sending unsolicited MWI to all endpoints on startup. | 13.12.0, 14.1.0 |
| [mwi\_tps\_queue\_high](#mwi_tps_queue_high) | Unsigned Integer | 500 | false | MWI taskprocessor high water alert trigger level. | 13.12.0, 14.1.0 |
| [mwi\_tps\_queue\_low](#mwi_tps_queue_low) | Integer | -1 | false | MWI taskprocessor low water clear alert level. | 13.12.0, 14.1.0 |
| norefersub | Boolean | yes | false | Advertise support for RFC4488 REFER subscription suppression | 13.27.0, 16.4.0 |
| regcontext | String |  | false | When set, Asterisk will dynamically create and destroy a NoOp priority 1 extension for a given peer who registers or unregisters with us. | 13.8.0 |
| send\_contact\_status\_on\_update\_registration | Boolean | no | false | Enable sending AMI ContactStatus event when a device refreshes its registration. | 16.2.0 |
| [taskprocessor\_overload\_trigger](#taskprocessor_overload_trigger) | Custom | global | false | Trigger scope for taskprocessor overloads | 13.26.0, 16.3.0 |
| type | None |  | false | Must be of type 'global' UNLESS the object name is 'global'. | 12.0.0 |
| [unidentified\_request\_count](#unidentified_request_count) | Unsigned Integer | 5 | false | The number of unidentified requests from a single IP to allow. | 13.10.0 |
| [unidentified\_request\_period](#unidentified_request_period) | Unsigned Integer | 5 | false | The number of seconds over which to accumulate unidentified requests. | 13.10.0 |
| unidentified\_request\_prune\_interval | Unsigned Integer | 30 | false | The interval at which unidentified requests are older than twice the unidentified\_request\_period are pruned. | 13.10.0 |
| [use\_callerid\_contact](#use_callerid_contact) | Boolean | no | false | Place caller-id information into Contact header | 13.24.0, 16.1.0 |
| user\_agent | String | Asterisk PBX GIT-20-fec6f30107 | false | Value used in User-Agent header for SIP requests and Server header for SIP responses. | 12.0.0 |

#### Configuration Option Descriptions

##### all\_codecs\_on\_empty\_reinvite

Since: 16.30.0, 18.16.0, 19.8.0, 20.1.0

On reception of a re-INVITE without SDP Asterisk will send an SDP offer in the 200 OK response containing all configured codecs on the endpoint, instead of simply those that have already been negotiated. RFC 3261 specifies this as a SHOULD requirement.

##### allow\_sending\_180\_after\_183

Since: 16.26.0, 18.12.0, 19.4.0

Allow Asterisk to send 180 Ringing to an endpoint after 183 Session Progress has been send. If disabled Asterisk will instead send only a 183 Session Progress to the endpoint. (default: "no")

##### default\_auth\_algorithms\_uac

Since: 20.12.0, 21.7.0, 22.2.0

Valid values:

- `md5` - Supported by all versions of OpenSSL and pjproject
- `sha-256` - Supported by all versions of OpenSSL but only pjproject versions > 2.14.1
- `sha-512-256` - Supported by OpenSSL versions >= 1.1.1 and pjproject versions > 2.14.1  
   If not specified, the default is 'MD5' only.

##### default\_auth\_algorithms\_uas

Since: 20.12.0, 21.7.0, 22.2.0

Valid values:

- `md5` - Supported by all versions of OpenSSL and pjproject
- `sha-256` - Supported by all versions of OpenSSL but only pjproject versions > 2.14.1
- `sha-512-256` - Supported by OpenSSL versions >= 1.1.1 and pjproject versions > 2.14.1  
   If not specified, the default is 'MD5' only.

##### disable\_multi\_domain

Since: 13.12.0, 14.1.0

If disabled it can improve realtime performance by reducing the number of database requests.

##### endpoint\_identifier\_order

Since: 13.3.0

Note

One of the identifiers is "auth\_username" which matches on the username in an Authentication header. This method has some security considerations because an Authentication header is not present on the first message of a dialog when digest authentication is used. The client can't generate it until the server sends the challenge in a 401 response. Since Asterisk normally sends a security event when an incoming request can't be matched to an endpoint, using auth\_username requires that the security event be deferred until a request is received with the Authentication header and only generated if the username doesn't result in a match. This may result in a delay before an attack is recognized. You can control how many unmatched requests are received from a single ip address before a security event is generated using the unidentified\_request parameters.

##### ignore\_uri\_user\_options

Since: 13.12.0, 14.1.0

If you have this option enabled and there are semicolons in the user field of a SIP URI then the field is truncated at the first semicolon. This effectively makes the semicolon a non-usable character for PJSIP endpoint names, extensions, and AORs. This can be useful for improving compatibility with an ITSP that likes to use user options for whatever reason.

Example: Sample SIP URI

```
sip:1235557890;phone-context=national@x.x.x.x;user=phone
```

Example: Sample SIP URI user field

```
1235557890;phone-context=national
```

Example: Sample SIP URI user field truncated

```
1235557890
```

Note

The caller-id and redirecting number strings obtained from incoming SIP URI user fields are always truncated at the first semicolon.

##### mwi\_disable\_initial\_unsolicited

Since: 13.12.0, 14.1.0

When the initial unsolicited MWI notification are enabled on startup then the initial notifications get sent at startup. If you have a lot of endpoints (thousands) that use unsolicited MWI then you may want to consider disabling the initial startup notifications.

When the initial unsolicited MWI notifications are disabled on startup then the notifications will start on the endpoint's next contact update.

##### mwi\_tps\_queue\_high

Since: 13.12.0, 14.1.0

On a heavily loaded system you may need to adjust the taskprocessor queue limits. If any taskprocessor queue size reaches its high water level then pjsip will stop processing new requests until the alert is cleared. The alert clears when all alerting taskprocessor queues have dropped to their low water clear level.

##### mwi\_tps\_queue\_low

Since: 13.12.0, 14.1.0

On a heavily loaded system you may need to adjust the taskprocessor queue limits. If any taskprocessor queue size reaches its high water level then pjsip will stop processing new requests until the alert is cleared. The alert clears when all alerting taskprocessor queues have dropped to their low water clear level.

Note

Set to -1 for the low water level to be 90% of the high water level.

##### taskprocessor\_overload\_trigger

Since: 13.26.0, 16.3.0

This option specifies the trigger the distributor will use for detecting taskprocessor overloads. When it detects an overload condition, the distrubutor will stop accepting new requests until the overload is cleared.

- `global` - (default) Any taskprocessor overload will trigger.
- `pjsip_only` - Only pjsip taskprocessor overloads will trigger.
- `none` - No overload detection will be performed.

Warning

The "none" and "pjsip\_only" options should be used with extreme caution and only to mitigate specific issues. Under certain conditions they could make things worse.

##### unidentified\_request\_count

Since: 13.10.0

If 'unidentified\_request\_count' unidentified requests are received during 'unidentified\_request\_period', a security event will be generated.

##### unidentified\_request\_period

Since: 13.10.0

If 'unidentified\_request\_count' unidentified requests are received during 'unidentified\_request\_period', a security event will be generated.

##### use\_callerid\_contact

Since: 13.24.0, 16.1.0

This option will cause Asterisk to place caller-id information into generated Contact headers.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
