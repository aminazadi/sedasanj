---
title: "AMI, AGI, and ARI Interfaces in Issabelâ\x80\x8B"
source: https://ccmanual.issabel.com/en/api/ami-agi-ari.html
system: issabel
component: en
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# AMI, AGI, and ARI Interfaces in Issabel [â](#ami-agi-and-ari-interfaces-in-issabel)

  

`Issabel` is built on `Asterisk`, which means you can directly access its standard interfaces: `AMI (Asterisk Manager Interface)`, `AGI (Asterisk Gateway Interface)`, and `ARI (Asterisk REST Interface)` to extend or customize the behavior of the `PBX` beyond what the Issabel web interface allows. Below is a description of what you can do with each:

## AMI â Asterisk Manager Interface [â](#ami-â-asterisk-manager-interface)

**Usage in Issabel:**  
`Issabel` already uses `AMI` internally (for example, for `FOP2`, call monitoring, statistics), but you can also connect to the `PBX` system yourself.

### What can you do? [â](#what-can-you-do)

- Monitor real-time events such as:
- - Call starts/ends.
  - SIP extension registration.
  - Agent status changes.
- Execute actions such as:
- - Originate calls **(Originate)** from external systems (e.g., a CRM).
  - Hang up calls, move them between queues or bridges.
  - Control recordings and live monitoring.

**Real example:** A `CRM` that, when clicking on the customer's number, uses `AMI` to trigger an automatic call from the agent's phone.

## AGI â Asterisk Gateway Interface [â](#agi-â-asterisk-gateway-interface)

**Usage in Issabel:**  
You can create `AGI` scripts in `PHP`, `Python`, or `Bash` that run as part of the `Issabel` dialplan.

### What can you do? [â](#what-can-you-do-1)

- Create dynamic `IVRs` that:
- - Query databases.
  - Validate identity (with PIN, ID, etc.).
  - Control which message or destination is played in real time.
- Automate complex conditional logic during a call.
- Integrate with external systems (databases, CRMs, bots, etc.).

**Real example:** A call center that needs to validate the customer's ID in its database before allowing the call to reach an agent.

## ARI â Asterisk REST Interface [â](#ari-â-asterisk-rest-interface)

**Usage in Issabel:**  
`ARI` is not enabled by default in `Issabel`, but it can be enabled in advanced installations for custom projects.

### What can you do? [â](#what-can-you-do-2)

- Create custom `VoIP` applications with full control over:
- - Call creation and management.
  - Dynamic joining in conferences or bridges.
  - Audio playback, recording, and media control.
- Develop your own interfaces such as `softswitch` or contact center on top of `Asterisk`.

**Real example:** An integrator creates a microservice that detects incoming calls and routes them dynamically according to external business rules, all via `REST API`.

## Considerations [â](#considerations)

| Interface | Enabled by default in Issabel? | Complexity level | Ideal use cases |
| --- | --- | --- | --- |
| `AMI` | â Yes | Medium | Real-time integrations, click-to-call |
| `AGI` | â Yes (used in IVRs by default) | Medium | Dynamic IVRs, external validations |
| `ARI` | X No (requires manual configuration) | Advanced | Custom VoIP applications, media control |

For more information about each of these interfaces, you can consult the official `Asterisk` documentation:

- [`AMI`](https://docs.asterisk.org/Configuration/Interfaces/Asterisk-Manager-Interface-AMI/)
- [`AGI`](https://docs.asterisk.org/Configuration/Interfaces/Asterisk-Gateway-Interface-AGI/)
- [`ARI`](https://docs.asterisk.org/Configuration/Interfaces/Asterisk-REST-Interface-ARI/)

If there is any incorrect or incomplete information, or additional information needs to be generated, please write to [isscc@issabel.com](mailto:isscc@issabel.com).
