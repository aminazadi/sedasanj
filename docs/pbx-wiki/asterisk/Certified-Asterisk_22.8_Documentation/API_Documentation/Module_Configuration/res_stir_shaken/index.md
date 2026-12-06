---
title: 'res_stir_shaken: STIR/SHAKEN module for Asterisk¶'
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Module_Configuration/res_stir_shaken/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# res\_stir\_shaken: STIR/SHAKEN module for Asterisk

This configuration documentation is for functionality provided by res\_stir\_shaken.

## Configuration File: stir\_shaken.conf

### [attestation]: STIR/SHAKEN attestation options

### Since

18.22.0, 20.7.0, 21.2.0

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| attest\_level | Custom | not\_set | false | Attestation level | 18.22.0, 20.7.0, 21.2.0 |
| check\_tn\_cert\_public\_url | Custom | no | false | On load, Retrieve all TN's certificates and validate their dates | 18.22.0, 20.7.0, 21.2.0 |
| global\_disable | Boolean | no | false | Globally disable verification | 18.22.0, 20.7.0, 21.2.0 |
| private\_key\_file | String |  | false | File path to a certificate | 18.22.0, 20.7.0, 21.2.0 |
| [public\_cert\_url](#public_cert_url) | String |  | false | URL to the public certificate | 18.22.0, 20.7.0, 21.2.0 |
| send\_mky | Custom | no | false | Send a media key (mky) grant in the attestation for DTLS calls. (not common) | 18.22.0, 20.7.0, 21.2.0 |
| [unknown\_tn\_attest\_level](#unknown_tn_attest_level) | Custom | not\_set | false | Attestation level to use for unknown TNs | 20.12.0, 21.7.0, 22.2.0 |

#### Configuration Option Descriptions

##### public\_cert\_url

Since: 18.22.0, 20.7.0, 21.2.0

Must be a valid http, or https, URL.

##### unknown\_tn\_attest\_level

Since: 20.12.0, 21.7.0, 22.2.0

Normally if a callerid TN isn't configured in stir\_shaken.conf no Identity header will be created. If this option is set, however, an Identity header will be sent using this attestation level. Since there's no TN object, you must ensure that a private\_key\_file and public\_cert\_url are configured in the attestation or profile objects for this to work.

### [tn]: STIR/SHAKEN TN options

### Since

18.22.0, 20.7.0, 21.2.0

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| attest\_level | Custom | not\_set | false | Attestation level | 18.22.0, 20.7.0, 21.2.0 |
| check\_tn\_cert\_public\_url | Custom | not\_set | false | On load, Retrieve all TN's certificates and validate their dates | 18.22.0, 20.7.0, 21.2.0 |
| private\_key\_file | String |  | false | File path to a certificate | 18.22.0, 20.7.0, 21.2.0 |
| [public\_cert\_url](#public_cert_url) | String |  | false | URL to the public certificate | 18.22.0, 20.7.0, 21.2.0 |
| send\_mky | Custom | not\_set | false | Send a media key (mky) grant in the attestation for DTLS calls. (not common) | 18.22.0, 20.7.0, 21.2.0 |
| type | None |  | false | Must be of type 'tn'. | 18.22.0, 20.7.0, 21.2.0 |

#### Configuration Option Descriptions

##### public\_cert\_url

Since: 18.22.0, 20.7.0, 21.2.0

Must be a valid http, or https, URL.

### [verification]: STIR/SHAKEN verification options

### Since

18.22.0, 20.7.0, 21.2.0

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| [ca\_file](#ca_file) | String |  | false | Path to a file containing one or more CA certs in PEM format | 18.22.0, 20.7.0, 21.2.0 |
| [ca\_path](#ca_path) | String |  | false | Path to a directory containing one or more hashed CA certs | 18.22.0, 20.7.0, 21.2.0 |
| cert\_cache\_dir | String | /var/lib/asterisk/keys/stir\_shaken/cache | false | Directory to cache retrieved verification certs | 18.22.0, 20.7.0, 21.2.0 |
| [crl\_file](#crl_file) | String |  | false | Path to a file containing one or more CRLs in PEM format | 18.22.0, 20.7.0, 21.2.0 |
| [crl\_path](#crl_path) | String |  | false | Path to a directory containing one or more hashed CRLs | 18.22.0, 20.7.0, 21.2.0 |
| curl\_timeout | Unsigned Integer | 2 | false | Maximum time to wait to CURL certificates | 18.22.0, 20.7.0, 21.2.0 |
| [failure\_action](#failure_action) | Custom | continue | false | The default failure action when not set on a profile | 18.22.0, 20.7.0, 21.2.0 |
| global\_disable | Boolean | no | false | Globally disable verification | 18.22.0, 20.7.0, 21.2.0 |
| ignore\_sip\_date\_header | Custom | no | false | When set to true, will cause the verification process to not consider a missing or invalid SIP "Date" header to be a failure. This will make the IAT the sole "truth" for Date in the verification process. | 20.15.0, 21.10.0, 22.5.0 |
| load\_system\_certs | Custom | no | false | A boolean indicating whether trusted CA certificates should be loaded from the system | 18.22.0, 20.7.0, 21.2.0 |
| max\_cache\_entry\_age | Unsigned Integer | 3600 | false | Number of seconds a cache entry may be behind current time | 18.22.0, 20.7.0, 21.2.0 |
| max\_cache\_size | Unsigned Integer | 1000 | false | Maximum size to use for caching public keys | 18.22.0, 20.7.0, 21.2.0 |
| max\_date\_header\_age | Unsigned Integer | 15 | false | Number of seconds a SIP Date header may be behind current time | 18.22.0, 20.7.0, 21.2.0 |
| max\_iat\_age | Unsigned Integer | 15 | false | Number of seconds an iat grant may be behind current time | 18.22.0, 20.7.0, 21.2.0 |
| relax\_x5u\_path\_restrictions | Custom | no | false | Relaxes check for query parameters, user/password, etc. in incoming Identity header x5u URLs. | 18.22.0, 20.7.0, 21.2.0 |
| relax\_x5u\_port\_scheme\_restrictions | Custom | no | false | Relaxes check for "https" and port 443 or 8443 in incoming Identity header x5u URLs. | 18.22.0, 20.7.0, 21.2.0 |
| [untrusted\_cert\_file](#untrusted_cert_file) | String |  | false | Path to a file containing one or more untrusted cert in PEM format used to verify CRLs | 18.22.0, 20.7.0, 21.2.0 |
| [untrusted\_cert\_path](#untrusted_cert_path) | String |  | false | Path to a directory containing one or more hashed untrusted certs used to verify CRLs | 18.22.0, 20.7.0, 21.2.0 |
| use\_rfc9410\_responses | Custom | no | false | RFC9410 uses the STIR protocol on Reason headers instead of the SIP protocol | 18.22.0, 20.7.0, 21.2.0 |
| x5u\_acl | Custom |  | false | An existing ACL from acl.conf to use when checking hostnames in incoming Identity header x5u URLs. | 18.22.0, 20.7.0, 21.2.0 |
| x5u\_deny | Custom |  | false | An IP or subnet to deny checking hostnames in incoming Identity header x5u URLs. | 18.22.0, 20.7.0, 21.2.0 |
| x5u\_permit | Custom |  | false | An IP or subnet to permit when checking hostnames in incoming Identity header x5u URLs. | 18.22.0, 20.7.0, 21.2.0 |

#### Configuration Option Descriptions

##### ca\_file

Since: 18.22.0, 20.7.0, 21.2.0

These certs are used to verify the chain of trust for the certificate retrieved from the X5U Identity header parameter. This file must have the root CA certificate, the certificate of the issuer of the X5U certificate, and any intermediate certificates between them.

See https://docs.asterisk.org/Deployment/STIR-SHAKEN/ for more information.

##### ca\_path

Since: 18.22.0, 20.7.0, 21.2.0

These certs are used to verify the chain of trust for the certificate retrieved from the X5U Identity header parameter. This file must have the root CA certificate, the certificate of the issuer of the X5U certificate, and any intermediate certificates between them.

See https://docs.asterisk.org/Deployment/STIR-SHAKEN/ for more information.

For this option, the individual certificates must be placed in the directory specified and hashed using the 'openssl rehash' command.

See https://docs.asterisk.org/Deployment/STIR-SHAKEN/ for more information.

##### crl\_file

Since: 18.22.0, 20.7.0, 21.2.0

If you with to check if the certificate in the X5U Identity header parameter has been revoked, you'll need the certificate revocation list generated by the issuer.

See https://docs.asterisk.org/Deployment/STIR-SHAKEN/ for more information.

##### crl\_path

Since: 18.22.0, 20.7.0, 21.2.0

If you with to check if the certificate in the X5U Identity header parameter has been revoked, you'll need the certificate revocation list generated by the issuer.

See https://docs.asterisk.org/Deployment/STIR-SHAKEN/ for more information.

For this option, the individual CRLs must be placed in the directory specified and hashed using the 'openssl rehash' command.

See https://docs.asterisk.org/Deployment/STIR-SHAKEN/ for more information.

##### failure\_action

Since: 18.22.0, 20.7.0, 21.2.0

- `continue` - If set to 'continue', continue and let the dialplan decide what action to take.
- `reject_request` - If set to 'reject\_request', reject the incoming request with response codes defined in RFC8224.
- `continue_return_reason` - If set to 'return\_reason', continue to the dialplan but add a 'Reason' header to the sender in the next provisional response.

##### untrusted\_cert\_file

Since: 18.22.0, 20.7.0, 21.2.0

If you with to check if the certificate in the X5U Identity header parameter has been revoked, you'll need the certificate revocation list generated by the issuer. Unfortunately, sometimes the CRLs are signed by a different CA than the certificate being verified. In this case, you may need to provide the untrusted certificate to verify the CRL.

See https://docs.asterisk.org/Deployment/STIR-SHAKEN/ for more information.

##### untrusted\_cert\_path

Since: 18.22.0, 20.7.0, 21.2.0

If you with to check if the certificate in the X5U Identity header parameter has been revoked, you'll need the certificate revocation list generated by the issuer. Unfortunately, sometimes the CRLs are signed by a different CA than the certificate being verified. In this case, you may need to provide the untrusted certificate to verify the CRL.

See https://docs.asterisk.org/Deployment/STIR-SHAKEN/ for more information.

For this option, the individual certificates must be placed in the directory specified and hashed using the 'openssl rehash' command.

See https://docs.asterisk.org/Deployment/STIR-SHAKEN/ for more information.

### [profile]: STIR/SHAKEN profile configuration options

### Since

18.22.0, 20.7.0, 21.2.0

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| attest\_level | Custom | not\_set | false | Attestation level | 18.22.0, 20.7.0, 21.2.0 |
| [ca\_file](#ca_file) | String |  | false | Path to a file containing one or more CA certs in PEM format | 18.22.0, 20.7.0, 21.2.0 |
| [ca\_path](#ca_path) | String |  | false | Path to a directory containing one or more hashed CA certs | 18.22.0, 20.7.0, 21.2.0 |
| cert\_cache\_dir | String |  | false | Directory to cache retrieved verification certs | 18.22.0, 20.7.0, 21.2.0 |
| check\_tn\_cert\_public\_url | Custom | not\_set | false | On load, Retrieve all TN's certificates and validate their dates | 18.22.0, 20.7.0, 21.2.0 |
| [crl\_file](#crl_file) | String |  | false | Path to a file containing one or more CRLs in PEM format | 18.22.0, 20.7.0, 21.2.0 |
| [crl\_path](#crl_path) | String |  | false | Path to a directory containing one or more hashed CRLs | 18.22.0, 20.7.0, 21.2.0 |
| curl\_timeout | Unsigned Integer | 0 | false | Maximum time to wait to CURL certificates | 18.22.0, 20.7.0, 21.2.0 |
| [endpoint\_behavior](#endpoint_behavior) | Custom | off | false | Actions performed when an endpoint references this profile | 18.22.0, 20.7.0, 21.2.0 |
| [failure\_action](#failure_action) | Custom | continue | false | The default failure action when not set on a profile | 18.22.0, 20.7.0, 21.2.0 |
| ignore\_sip\_date\_header | Custom | not\_set | false | When set to true, will cause the verification process to not consider a missing or invalid SIP "Date" header to be a failure. This will make the IAT the sole "truth" for Date in the verification process. | 20.15.0, 21.10.0, 22.5.0 |
| load\_system\_certs | Custom | not\_set | false | A boolean indicating whether trusted CA certificates should be loaded from the system | 18.22.0, 20.7.0, 21.2.0 |
| max\_cache\_entry\_age | Unsigned Integer | 0 | false | Number of seconds a cache entry may be behind current time | 18.22.0, 20.7.0, 21.2.0 |
| max\_cache\_size | Unsigned Integer | 0 | false | Maximum size to use for caching public keys | 18.22.0, 20.7.0, 21.2.0 |
| max\_date\_header\_age | Unsigned Integer | 0 | false | Number of seconds a SIP Date header may be behind current time | 18.22.0, 20.7.0, 21.2.0 |
| max\_iat\_age | Unsigned Integer | 0 | false | Number of seconds an iat grant may be behind current time | 18.22.0, 20.7.0, 21.2.0 |
| private\_key\_file | String |  | false | File path to a certificate | 18.22.0, 20.7.0, 21.2.0 |
| [public\_cert\_url](#public_cert_url) | String |  | false | URL to the public certificate | 18.22.0, 20.7.0, 21.2.0 |
| relax\_x5u\_path\_restrictions | Custom | not\_set | false | Relaxes check for query parameters, user/password, etc. in incoming Identity header x5u URLs. | 18.22.0, 20.7.0, 21.2.0 |
| relax\_x5u\_port\_scheme\_restrictions | Custom | not\_set | false | Relaxes check for "https" and port 443 or 8443 in incoming Identity header x5u URLs. | 18.22.0, 20.7.0, 21.2.0 |
| send\_mky | Custom | not\_set | false | Send a media key (mky) grant in the attestation for DTLS calls. (not common) | 18.22.0, 20.7.0, 21.2.0 |
| type | None |  | false | Must be of type 'profile'. | 18.22.0, 20.7.0, 21.2.0 |
| [unknown\_tn\_attest\_level](#unknown_tn_attest_level) | Custom | not\_set | false | Attestation level to use for unknown TNs | 20.12.0, 21.7.0, 22.2.0 |
| [untrusted\_cert\_file](#untrusted_cert_file) | String |  | false | Path to a file containing one or more untrusted cert in PEM format used to verify CRLs | 18.22.0, 20.7.0, 21.2.0 |
| [untrusted\_cert\_path](#untrusted_cert_path) | String |  | false | Path to a directory containing one or more hashed untrusted certs used to verify CRLs | 18.22.0, 20.7.0, 21.2.0 |
| use\_rfc9410\_responses | Custom | not\_set | false | RFC9410 uses the STIR protocol on Reason headers instead of the SIP protocol | 18.22.0, 20.7.0, 21.2.0 |
| x5u\_acl | Custom |  | false | An existing ACL from acl.conf to use when checking hostnames in incoming Identity header x5u URLs. | 18.22.0, 20.7.0, 21.2.0 |
| x5u\_deny | Custom |  | false | An IP or subnet to deny checking hostnames in incoming Identity header x5u URLs. | 18.22.0, 20.7.0, 21.2.0 |
| x5u\_permit | Custom |  | false | An IP or subnet to permit when checking hostnames in incoming Identity header x5u URLs. | 18.22.0, 20.7.0, 21.2.0 |

#### Configuration Option Descriptions

##### ca\_file

Since: 18.22.0, 20.7.0, 21.2.0

These certs are used to verify the chain of trust for the certificate retrieved from the X5U Identity header parameter. This file must have the root CA certificate, the certificate of the issuer of the X5U certificate, and any intermediate certificates between them.

See https://docs.asterisk.org/Deployment/STIR-SHAKEN/ for more information.

##### ca\_path

Since: 18.22.0, 20.7.0, 21.2.0

These certs are used to verify the chain of trust for the certificate retrieved from the X5U Identity header parameter. This file must have the root CA certificate, the certificate of the issuer of the X5U certificate, and any intermediate certificates between them.

See https://docs.asterisk.org/Deployment/STIR-SHAKEN/ for more information.

For this option, the individual certificates must be placed in the directory specified and hashed using the 'openssl rehash' command.

See https://docs.asterisk.org/Deployment/STIR-SHAKEN/ for more information.

##### crl\_file

Since: 18.22.0, 20.7.0, 21.2.0

If you with to check if the certificate in the X5U Identity header parameter has been revoked, you'll need the certificate revocation list generated by the issuer.

See https://docs.asterisk.org/Deployment/STIR-SHAKEN/ for more information.

##### crl\_path

Since: 18.22.0, 20.7.0, 21.2.0

If you with to check if the certificate in the X5U Identity header parameter has been revoked, you'll need the certificate revocation list generated by the issuer.

See https://docs.asterisk.org/Deployment/STIR-SHAKEN/ for more information.

For this option, the individual CRLs must be placed in the directory specified and hashed using the 'openssl rehash' command.

See https://docs.asterisk.org/Deployment/STIR-SHAKEN/ for more information.

##### endpoint\_behavior

Since: 18.22.0, 20.7.0, 21.2.0

- `off` - Don't do any STIR/SHAKEN processing.
- `attest` - Attest on outgoing calls.
- `verify` - Verify incoming calls.
- `on` - Attest outgoing calls and verify incoming calls.

##### failure\_action

Since: 18.22.0, 20.7.0, 21.2.0

- `continue` - If set to 'continue', continue and let the dialplan decide what action to take.
- `reject_request` - If set to 'reject\_request', reject the incoming request with response codes defined in RFC8224.
- `continue_return_reason` - If set to 'return\_reason', continue to the dialplan but add a 'Reason' header to the sender in the next provisional response.

##### public\_cert\_url

Since: 18.22.0, 20.7.0, 21.2.0

Must be a valid http, or https, URL.

##### unknown\_tn\_attest\_level

Since: 20.12.0, 21.7.0, 22.2.0

Normally if a callerid TN isn't configured in stir\_shaken.conf no Identity header will be created. If this option is set, however, an Identity header will be sent using this attestation level. Since there's no TN object, you must ensure that a private\_key\_file and public\_cert\_url are configured in the attestation or profile objects for this to work.

##### untrusted\_cert\_file

Since: 18.22.0, 20.7.0, 21.2.0

If you with to check if the certificate in the X5U Identity header parameter has been revoked, you'll need the certificate revocation list generated by the issuer. Unfortunately, sometimes the CRLs are signed by a different CA than the certificate being verified. In this case, you may need to provide the untrusted certificate to verify the CRL.

See https://docs.asterisk.org/Deployment/STIR-SHAKEN/ for more information.

##### untrusted\_cert\_path

Since: 18.22.0, 20.7.0, 21.2.0

If you with to check if the certificate in the X5U Identity header parameter has been revoked, you'll need the certificate revocation list generated by the issuer. Unfortunately, sometimes the CRLs are signed by a different CA than the certificate being verified. In this case, you may need to provide the untrusted certificate to verify the CRL.

See https://docs.asterisk.org/Deployment/STIR-SHAKEN/ for more information.

For this option, the individual certificates must be placed in the directory specified and hashed using the 'openssl rehash' command.

See https://docs.asterisk.org/Deployment/STIR-SHAKEN/ for more information.

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
