---
title: "Firewall Setupâ\x80\x8B"
source: https://ccmanual.issabel.com/en/previous-requirements/firewall-setup.html
system: issabel
component: en
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Firewall Setup [â](#firewall-setup)

  

Before installing the `Issabel Contact Center` module, it is necessary to check that all `Firewall` configurations are implemented correctly. Therefore, it is important to adjust the firewall rules to allow voice and data traffic, ensuring that the necessary ports are open. It is necessary to adjust the rules to allow or deny connections from certain IP addresses according to the operational needs of the Contact Center.   
 To review the `Firewall` rules, it is necessary to enter:   
`Security` -> `Firewall` -> `Firewall Rules`. If the `Firewall` is disabled, it is highly recommended to enable it.

![Firewall Rules](/assets/firewall_rules_en.1HLFsHPH.webp)

To check the ports allowed by the `Firewall`, it is necessary to enter:   
`Security` -> `Firewall` -> `Define Ports`. There, it is necessary to check that port 4445 is assigned to the `FOP2` service. If it is not found in the list, it is necessary to define that port.

![Port Definition](/assets/port_list_en.QCz9_i-T.webp)

![Port Definition](/assets/port_definition_en.5sr36odS.webp)

These configurations are usually done automatically when `Issabel` is installed. However, it is advisable to verify that everything is structured correctly.

  

If there is any incorrect or incomplete information, or additional information needs to be generated, please write to [isscc@issabel.com](mailto:isscc@issabel.com)
