---
title: "ConfiguraciÃ³n de Firewallâ\x80\x8B"
source: https://ccmanual.issabel.com/es/previous-requirements/firewall-setup.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# ConfiguraciÃ³n de Firewall [â](#configuracion-de-firewall)

  

Antes de instalar el mÃ³dulo de `Issabel Contact Center` es necesario revisar que todas las configuraciones de `Firewall` estÃ©n implementadas correctamente. Por lo tanto, es importante ajustar las reglas del firewall para permitir el trÃ¡fico de voz y datos, asegurando que los puertos necesarios estÃ©n abiertos. Es necesario ajustar las reglas para permitir o denegar las conexiones desde ciertas direcciones IP de acuerdo a las necesidades de operaciÃ³n del Contact Center.   
 Para revisar las reglas del `Firewall`, es necesario ingresar a:   
`Seguridad` -> `Cortafuegos (Firewall)` -> `Reglas del Cortafuegos`. Si el `Firewall` estÃ¡ desactivado, es muy recomendable activarlo.

![Reglas de Firewall](/assets/firewall_rules_es.znimY4_n.webp)

Para revisar las puertos permitidos por el `Firewall`, es necesario ingresar a:   
`Seguridad` -> `Cortafuegos (Firewall)` -> `Definir Puertos`. AhÃ­, es necesario comprobar que el puerto 4445 estÃ© asignado al servicio de `FOP2`. De no encontrarlo en la lista, es necesario definir el dicho puerto.

![DefiniciÃ³n de Puertos](/assets/port_list_es.He6ogriE.webp)

![DefiniciÃ³n de puerto](/assets/port_definition_es.PCxmWSoo.webp)

Estas configuraciones suelen realizarse de manera automÃ¡tica al momento de la instalaciÃ³n de `Issabel`. Sin embargo, es recomendable verificar que todo estÃ© estructurado correctamente.

  

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
